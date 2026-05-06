"""Resolve service site UIDs to display names using aprima_list_service_site."""

from __future__ import annotations

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.aprema.service_site import ServiceSiteAcuronModel


async def resolve_service_site_names(
    session: AsyncSession, site_uids: List[str]
) -> Dict[str, str]:
    """
    Resolve service site UIDs to display names using aprima_list_service_site.
    Returns uid -> name (or uid if not found / table missing).
    """
    if not site_uids:
        return {}
    seen = list(dict.fromkeys(str(u) for u in site_uids if u is not None))
    try:
        stmt = select(
            ServiceSiteAcuronModel.servicesiteuid,
            ServiceSiteAcuronModel.name,
        ).where(ServiceSiteAcuronModel.servicesiteuid.in_(seen))
        result = await session.execute(stmt)
        rows = result.all()
    except ProgrammingError:
        return {}
    return {
        row.servicesiteuid: (row.name or row.servicesiteuid or "").strip() or row.servicesiteuid
        for row in rows
        if row.servicesiteuid is not None
    }
