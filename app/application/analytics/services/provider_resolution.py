"""Resolve provider/patient UIDs to display names using aprima_provider (and optionally aprima_person)."""

from __future__ import annotations

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.aprema.provider import AprimaProviderModel


async def resolve_provider_names(
    session: AsyncSession, provider_uids: List[str]
) -> Dict[str, str]:
    """
    Resolve provider UIDs to display names using aprima_provider.
    Returns a dict mapping uid -> display name (or uid if not found / table missing).
    If aprima_provider does not exist or has no matching rows, missing uids stay as-is in the result.
    """
    if not provider_uids:
        return {}
    seen = list(dict.fromkeys(str(u) for u in provider_uids if u is not None))
    try:
        stmt = select(
            AprimaProviderModel.provideruid,
            AprimaProviderModel.name,
            AprimaProviderModel.fullname,
        ).where(AprimaProviderModel.provideruid.in_(seen))
        result = await session.execute(stmt)
        rows = result.all()
    except ProgrammingError:
        return {}
    out = {}
    for row in rows:
        uid = row.provideruid
        if uid is None:
            continue
        display = (row.name or row.fullname or uid) if row else uid
        out[uid] = display.strip() if isinstance(display, str) else str(display)
    return out
