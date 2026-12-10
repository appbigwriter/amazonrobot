from team_amazon.worker import _default_contexts


class PersistedContexts:
    def list_worker_contexts(self):
        return [{
            "operation_id": "op-1", "account_id": "seller-1",
            "marketplace_id": "A2Q3Y263D00KWC", "currency": "BRL",
            "timezone": "America/Sao_Paulo",
        }]


def test_worker_prefers_active_persisted_contexts():
    contexts = _default_contexts(PersistedContexts())
    assert len(contexts) == 1
    assert contexts[0].operation_id == "op-1"
    assert contexts[0].currency == "BRL"
    assert contexts[0].timezone == "America/Sao_Paulo"

