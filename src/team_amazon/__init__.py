"""Team Amazon: domínio mínimo seguro para operações assistidas.

Este pacote não se conecta à Amazon. Os adaptadores são deliberadamente
mock/assistidos até que uma capacidade externa seja validada.
"""

from .context import AccessContext, AuthorizationService, Principal, Session
from .models import CatalogItem, Offer, Product, ProductStore, Proposal, Revision

__all__ = [
    "AccessContext",
    "AuthorizationService",
    "Principal",
    "Session",
    "CatalogItem",
    "Offer",
    "Product",
    "ProductStore",
    "Proposal",
    "Revision",
]
