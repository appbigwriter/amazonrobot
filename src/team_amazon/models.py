"""Modelo de produto, catálogo, oferta e decisões versionadas (SPEC-02)."""

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from uuid import uuid4

from .contracts import ConflictError, DomainError


@dataclass(frozen=True)
class Product:
    id: str
    operation_id: str
    name: str
    archived: bool = False


@dataclass(frozen=True)
class CatalogItem:
    id: str
    product_id: str
    asin: str
    attributes: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Offer:
    id: str
    product_id: str
    account_id: str
    marketplace_id: str
    sku: str
    currency: str
    observed: dict[str, object] = field(default_factory=dict)
    desired: dict[str, object] | None = None
    submitted: dict[str, object] | None = None
    confirmed: dict[str, object] | None = None
    archived: bool = False
    version: int = 1


@dataclass(frozen=True)
class Revision:
    id: str
    proposal_id: str
    number: int
    desired: dict[str, object]
    status: str = "draft"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class Proposal:
    id: str
    case_id: str
    offer_id: str
    revisions: tuple[Revision, ...] = ()
    approved_revision_id: str | None = None


class ProductStore:
    def __init__(self) -> None:
        self.products: dict[str, Product] = {}
        self.catalog: dict[str, CatalogItem] = {}
        self.offers: dict[str, Offer] = {}
        self.proposals: dict[str, Proposal] = {}
        self.executions: list[dict] = []

    def add_product(self, operation_id: str, name: str) -> Product:
        product = Product(str(uuid4()), operation_id, name)
        self.products[product.id] = product
        return product

    def add_catalog_item(self, product_id: str, asin: str, attributes: dict | None = None) -> CatalogItem:
        self._product(product_id)
        item = CatalogItem(str(uuid4()), product_id, asin, attributes or {})
        self.catalog[item.id] = item
        return item

    def add_offer(self, product_id: str, account_id: str, marketplace_id: str, sku: str, currency: str, observed: dict | None = None) -> Offer:
        self._product(product_id)
        if any(o.account_id == account_id and o.marketplace_id == marketplace_id and o.sku == sku and not o.archived for o in self.offers.values()):
            raise DomainError("duplicate_sku", "SKU já existe na conta e marketplace.")
        offer = Offer(str(uuid4()), product_id, account_id, marketplace_id, sku, currency, observed or {})
        self.offers[offer.id] = offer
        return offer

    def propose(self, case_id: str, offer_id: str, desired: dict) -> Revision:
        offer = self.offers.get(offer_id)
        if not offer or offer.archived:
            raise DomainError("offer_not_found", "Oferta não encontrada.")
        proposal = next((p for p in self.proposals.values() if p.offer_id == offer_id and p.case_id == case_id), None)
        if proposal is None:
            proposal = Proposal(str(uuid4()), case_id, offer_id)
        rev = Revision(str(uuid4()), proposal.id, len(proposal.revisions) + 1, dict(desired))
        proposal = replace(proposal, revisions=proposal.revisions + (rev,))
        self.proposals[proposal.id] = proposal
        return rev

    def approve(self, proposal_id: str, revision_id: str) -> Proposal:
        p = self.proposals.get(proposal_id)
        if not p or revision_id not in {r.id for r in p.revisions}:
            raise DomainError("revision_not_found", "Revisão não pertence à proposta.")
        p = replace(p, approved_revision_id=revision_id)
        self.proposals[proposal_id] = p
        return p

    def update_offer(self, offer_id: str, expected_version: int, **changes) -> Offer:
        current = self.offers.get(offer_id)
        if not current:
            raise DomainError("offer_not_found", "Oferta não encontrada.")
        if expected_version != current.version:
            raise ConflictError()
        updated = replace(current, **changes, version=current.version + 1)
        self.offers[offer_id] = updated
        return updated

    def archive_product(self, product_id: str) -> Product:
        p = self._product(product_id)
        updated = replace(p, archived=True)
        self.products[product_id] = updated
        return updated

    def record_execution(self, execution: dict) -> dict:
        self.executions.append(dict(execution))
        return self.executions[-1]

    def active_products(self, operation_id: str) -> list[Product]:
        return [p for p in self.products.values() if p.operation_id == operation_id and not p.archived]

    def _product(self, product_id: str) -> Product:
        if product_id not in self.products:
            raise DomainError("product_not_found", "Produto não encontrado.")
        return self.products[product_id]

