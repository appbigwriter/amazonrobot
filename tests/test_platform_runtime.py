import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from team_amazon.components import AuditTimelineEvent, BoardCard, BudgetEnvelope, ContextualListingSchema, DraftStore, PauseController, TaskBoard, TimelineView, ValidatedForm, filter_timeline, merge_draft_values, paginate_timeline
from team_amazon.context import AccessContext, AuthorizationService, Principal
from team_amazon.contracts import AuthorizationError, ConflictError, DomainError
from team_amazon.evidence import EvidenceStore, Fact
from team_amazon.integrations import ImportService
from team_amazon.models import ProductStore
from team_amazon.viability import Capability, ViabilityMatrix
from team_amazon.metrics import MetricDefinition, MetricDictionary, MetricSeries, calculate, calculate_margin
from team_amazon.security import AuditEvent, AuditLog, InMemoryBackup, IsolationGuard, LoopGuard, Redactor
from team_amazon.workflow import Case, Task, Workflow
from team_amazon.execution import AutonomyPolicy, AutonomyRule, BudgetLedger, Execution, ExecutionService
from team_amazon.shared_bridge import context_scope, finding
from team_amazon.ui_contracts import ActionButton, ContextSelector, DiffViewer, IndicatorContract, MetricCard, RecoveryState, TableContract


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.auth = AuthorizationService()
        self.auth.register(Principal("u1", {"reader"}, operation_ids={"op"}, account_ids={"a"}, marketplace_ids={"m"}))
        self.context = AccessContext("op", "a", "m", "u1", 1, "BRL", "America/Sao_Paulo")

    def test_session_and_role_boundary(self):
        session = self.auth.authenticate("u1", self.context)
        self.assertTrue(self.auth.revalidate(session))
        with self.assertRaises(AuthorizationError):
            self.auth.require("u1", "approve", self.context)

    def test_revocation_blocks_existing_session(self):
        session = self.auth.authenticate("u1", self.context)
        self.auth.revoke("u1")
        self.assertFalse(self.auth.revalidate(session))
        self.auth.register(Principal("u2", {"reader"}, operation_ids={"op"}, account_ids={"a"}, marketplace_ids={"m"}))
        expired = self.auth.authenticate("u2", AccessContext("op", "a", "m", "u2", 1, "BRL", "UTC"))
        self.auth.expire(expired)
        self.assertFalse(self.auth.revalidate(expired))


class DomainTests(unittest.TestCase):
    def test_offer_identity_and_optimistic_conflict(self):
        store = ProductStore()
        product = store.add_product("op", "Produto")
        offer = store.add_offer(product.id, "a", "m", "SKU-1", "BRL")
        with self.assertRaises(DomainError):
            store.add_offer(product.id, "a", "m", "SKU-1", "BRL")
        with self.assertRaises(ConflictError):
            store.update_offer(offer.id, 99, observed={"price": 1})

    def test_import_preview_rejects_duplicate_and_preserves_provenance(self):
        service = ImportService()
        batch = service.preview("b1", [{"id": "x", "value": 1}, {"id": "x", "value": 2}], {"operation_id": "op", "account_id": "a", "period": "2026-01"}, "report.csv")
        self.assertEqual(len(batch.accepted), 1)
        self.assertEqual(len(batch.rejected), 1)
        service.commit("b1")
        second = service.preview("b2", [{"id": "x"}], {"operation_id": "op", "account_id": "a", "period": "2026-01"}, "report.csv")
        self.assertEqual(second.rejected[0]["reason"], "duplicate_or_missing_id")

    def test_evidence_scope_and_conflict(self):
        store = EvidenceStore()
        evidence = store.attach("e1", "op", "text/csv", "report.csv", b"sku,price\nA,2")
        fact = store.assert_fact(Fact("p1", "price", 2, (evidence.id,), "observed"))
        self.assertEqual(store.retrieve("op", "p1", "price")["facts"][0], fact)
        disputed = store.assert_fact(Fact("p1", "price", 3, (evidence.id,), "observed"))
        self.assertEqual(disputed.status, "disputed")
        self.assertEqual(store.retrieve("other", "p1", "price")["facts"], [])
        self.assertEqual(store.request_discard("e1", retention_expired=False, policy_approved=True)["status"], "retained")
        self.assertEqual(store.request_discard("e1", retention_expired=True, policy_approved=True)["status"], "discarded")


class ComponentTests(unittest.TestCase):
    def test_viability_and_assisted_mode(self):
        matrix = ViabilityMatrix()
        matrix.record(Capability("catalog.read", "official docs", ("read",)))
        self.assertFalse(matrix.can_write("catalog.read"))

    def test_connector_requires_grant_and_never_enables_external_write(self):
        from team_amazon.viability import MockConnector
        connector = MockConnector()
        self.assertEqual(connector.test_connection()["status"], "not_authorized")
        result = connector.test_connection(("read",), authorized=True, write_scope=True)
        self.assertEqual(result["status"], "simulated")
        self.assertFalse(result["can_write"])

    def test_pause_is_not_optimistic_and_budget_is_explicit(self):
        controller = PauseController()
        self.assertEqual(controller.request("same").status, "requested")
        self.assertEqual(controller.request("same").status, "requested")
        self.assertEqual(controller.confirm("same").status, "paused")
        envelope = BudgetEnvelope.calculate(100, 20, 10, 5, 5, "BRL")
        self.assertEqual(envelope.available_exposure, 60)
        self.assertTrue(controller.snapshot(current_generation=99)["stale"])
        with self.assertRaises(DomainError):
            controller.resume_checked(1, authorized=False, budget_valid=True)
        with self.assertRaises(DomainError):
            BudgetEnvelope.consolidate(envelope, BudgetEnvelope.calculate(10, 1, 1, 1, 1, "USD"))

    def test_metrics_do_not_turn_missing_data_into_zero(self):
        missing = calculate("conversion", None, 10)
        self.assertEqual(missing.status, "unavailable")
        zero = calculate("acos", 5, 0)
        self.assertEqual(zero.status, "not_calculable")
        dictionary = MetricDictionary()
        dictionary.register(MetricDefinition("orders_per_click", "orders", "clicks", "same_period", "report"))
        with self.assertRaises(ValueError):
            dictionary.require_compatible("orders_per_click", numerator="units", denominator="sessions", scope="same_period")
        margin = calculate_margin(100, {"cost": 20}, required_costs=("cost", "shipping"))
        self.assertEqual(margin.status, "estimated")

    def test_workflow_rejects_cycle_and_unverified_completion(self):
        workflow = Workflow()
        workflow.open_case(Case("c1", "op", "baixa visitação", "catálogo incompleto"))
        workflow.add_task(Task("t1", "c1", "Investigar", "u1", "relatório"))
        with self.assertRaises(DomainError):
            workflow.add_task(Task("t2", "c1", "Circular", "u1", "ok", depends_on=("t2",)))
        workflow.transition_case("c1", "investigating")
        workflow.transition_case("c1", "prepared")
        workflow.transition_case("c1", "executing")
        workflow.transition_case("c1", "verification")
        with self.assertRaises(DomainError):
            workflow.transition_case("c1", "completed")
        self.assertEqual(workflow.transition_case("c1", "completed", evidence=True).status, "completed")
        recurring = Workflow()
        recurring.open_case(Case("c2", "op", "repeat", "hypothesis"))
        task = Task("t1", "c2", "Repeat", "u1", "done")
        recurring.add_recurring(task, "same-input")
        self.assertEqual(recurring.add_recurring(Task("t2", "c2", "Repeat", "u1", "done"), "same-input").id, "t1")

    def test_execution_is_assisted_and_idempotent(self):
        service = ExecutionService()
        execution = service.prepare(Execution("x", "p", "r"), "r")
        first = service.send_assisted(execution.id, "idem")
        second = service.send_assisted(execution.id, "idem")
        self.assertIs(first, second)
        self.assertEqual(service.reconcile("x", confirmed=False).status, "unknown")
        self.assertEqual(service.reconcile("x", confirmed=False, partial=True).status, "partial")
        with self.assertRaises(DomainError):
            service.prepare_compensation("x", before={"price": 1}, after={"price": 2}, spend_consumed=True, authorized=False)
        self.assertTrue(service.prepare_compensation("x", before={"price": 1}, after={"price": 2}, spend_consumed=True, authorized=True)["irreversible"])
        ledger = BudgetLedger(5, "BRL")
        ledger.reserve(5)
        self.assertFalse(ledger.reconcile_unknown(5)["released"])

    def test_autonomy_simulation_and_revocation_do_not_expand_scope(self):
        policy = AutonomyPolicy()
        policy.configure(AutonomyRule("r1", "bid", frozenset({"campaign-1"}), 1, 10))
        self.assertEqual(policy.simulate("r1", action_class="bid", scope_id="campaign-1", amount=5)["status"], "allowed")
        self.assertEqual(policy.simulate("r1", action_class="bid", scope_id="campaign-2", amount=5)["status"], "review")
        policy.revoke("r1")
        self.assertEqual(policy.simulate("r1", action_class="bid", scope_id="campaign-1", amount=5)["status"], "review")

    def test_security_sanitizes_and_limits(self):
        self.assertNotIn("SECRET", Redactor.text("secret=SECRET"))
        log = AuditLog()
        log.record(AuditEvent("u", "read", "case", "c", "allowed", "corr"))
        self.assertEqual(len(log.by_correlation("corr")), 1)
        guard = LoopGuard(max_steps=1)
        self.assertTrue(guard.consume())
        self.assertFalse(guard.consume())
        backup = InMemoryBackup()
        backup.backup("s1", {"case": "c1", "history": ["h1"]})
        self.assertEqual(backup.restore("s1")["case"], "c1")
        with self.assertRaises(ValueError):
            backup.restore("s1", external_actions_unknown=True)

    def test_shared_contract_bridge_is_serializable(self):
        scope = context_scope({"account_id": "a", "marketplace_id": "m", "operation_id": "op"})
        self.assertTrue(scope.includes("a", "m"))
        self.assertEqual(finding("ok").classification, "confirmed")
        self.assertEqual(MetricCard(None, "unavailable", "BRL", "report", "2026-01").quality_state, "unavailable")
        self.assertEqual(DiffViewer({"title": "old"}, {"title": "new"}, "v2").revision, "v2")
        self.assertFalse(ActionButton("approve", reason_disabled="forbidden").pending)
        self.assertEqual(RecoveryState(("summary",), ("chart",)).visible_blocks, ("summary",))

    def test_timeline_order_filter_and_pagination(self):
        events = [AuditTimelineEvent("b", "2026-01-01T00:00:00Z", "u", "denied"), AuditTimelineEvent("a", "2026-01-01T00:00:00Z", "u", "allowed")]
        self.assertEqual([e.event_id for e in filter_timeline(events, result="allowed")], ["a"])
        page, cursor = paginate_timeline(events, size=1)
        self.assertEqual(page[0].event_id, "a")
        self.assertEqual(cursor, 1)
        view = TimelineView.from_events(events, coverage="partial")
        self.assertEqual(view.coverage, "partial")
        with self.assertRaises(DomainError):
            view.detail("a", authorized=False)

    def test_board_does_not_bypass_blocked_dependency(self):
        board = TaskBoard([BoardCard("c", "Card", "todo", "u", 1, ("pre",))])
        with self.assertRaises(DomainError):
            board.transition("c", "completed", has_evidence=True)

    def test_board_rejects_stale_revision_and_form_rejects_bad_upload(self):
        board = TaskBoard([BoardCard("c", "Card", "todo", "u", 1)])
        current = board.transition("c", "in_progress", expected_version=1)
        self.assertEqual(current.version, 2)
        with self.assertRaises(DomainError):
            board.transition("c", "completed", expected_version=1, has_evidence=True)
        rejected = ValidatedForm({}).validate_upload("x.exe", "application/octet-stream", 5)
        self.assertFalse(rejected["proof_available"])
        ready = ValidatedForm({}).validate_upload("proof.pdf", "application/pdf", 5)
        self.assertTrue(ValidatedForm.confirm_upload(ready, "e1")["proof_available"])
        drafts = DraftStore()
        self.assertEqual(drafts.save("d1", {"title": "x"})["revision"], 1)
        with self.assertRaises(DomainError):
            drafts.save("d1", {"title": "y"}, expected_revision=0)
        schema = ContextualListingSchema({"title": {"required": True}}, confirmed=False, source="unverified")
        self.assertFalse(schema.validate({"title": "x"})["valid"])

    def test_draft_three_way_merge_preserves_non_conflicting_changes(self):
        merged = merge_draft_values(
            {"title": "Base", "color": "blue", "size": "M"},
            {"title": "Meu título", "color": "blue", "size": "M"},
            {"title": "Base", "color": "red", "size": "M"},
        )
        self.assertEqual(merged, {"status": "merged", "values": {"color": "red", "size": "M", "title": "Meu título"}, "conflicts": []})
        drafts = DraftStore()
        drafts.save("merge-1", {"title": "Base", "color": "blue"})
        drafts.save("merge-1", {"title": "Remote", "color": "blue"}, expected_revision=1)
        conflict = drafts.merge("merge-1", {"title": "Base", "color": "blue"}, {"title": "Local", "color": "green"})
        self.assertEqual(conflict["status"], "conflict")
        self.assertEqual(conflict["conflicts"][0]["field"], "title")
        self.assertEqual(drafts.read("merge-1")["revision"], 2)

    def test_series_averages_only_observed_values_and_isolation(self):
        series = MetricSeries()
        series.put("2026-01", None)
        series.put("2026-02", 4)
        self.assertEqual(series.average(), 4)
        self.assertFalse(IsolationGuard.check("op1", "op2"))
        self.assertFalse(IsolationGuard.restore_allowed(external_actions_unknown=True))

    def test_context_selector_clears_product_after_confirmed_switch(self):
        context = AccessContext("op", "a", "m", "u1", 1, "BRL", "UTC")
        selector = ContextSelector(context, selected_product_id="p1")
        switched = AccessContext("op", "b", "m", "u1", 1, "BRL", "UTC")
        selector.request(switched)
        selector.confirm(switched)
        with self.assertRaises(ValueError):
            selector.require_product()


if __name__ == "__main__":
    unittest.main()
