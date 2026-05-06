"""Resolve person/patient UIDs to display names using aprima_person."""

from __future__ import annotations

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.aprema.person import AprimaPersonModel


async def resolve_person_names(
    session: AsyncSession, person_uids: List[str]
) -> Dict[str, str]:
    """
    Resolve person/patient UIDs to display names using aprima_person.
    Returns uid -> display name (name, fullname, or firstname + lastname, or uid if not found).
    """
    if not person_uids:
        return {}
    seen = list(dict.fromkeys(str(u) for u in person_uids if u is not None))
    try:
        stmt = select(
            AprimaPersonModel.personuid,
            AprimaPersonModel.name,
            AprimaPersonModel.fullname,
            AprimaPersonModel.firstname,
            AprimaPersonModel.lastname,
        ).where(AprimaPersonModel.personuid.in_(seen))
        result = await session.execute(stmt)
        rows = result.all()
    except ProgrammingError:
        return {}
    out = {}
    for row in rows:
        uid = row.personuid
        if uid is None:
            continue
        display = (
            row.name
            or row.fullname
            or (f"{row.firstname or ''} {row.lastname or ''}".strip() or uid)
        )
        out[uid] = display.strip() if isinstance(display, str) else str(display)
    return out
