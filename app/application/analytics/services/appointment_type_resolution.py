"""Resolve appointment type UIDs to display names using aprima_list_appointment_type."""

from __future__ import annotations

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.aprema.list_appointment_type import AprimaListAppointmentTypeModel


async def resolve_appointment_type_names(
    session: AsyncSession, type_uids: List[str]
) -> Dict[str, str]:
    """
    Resolve appointmenttypeuid to display name using aprima_list_appointment_type.
    Returns uid -> name (or uid if not found / table missing).
    """
    if not type_uids:
        return {}
    seen = list(dict.fromkeys(str(u) for u in type_uids if u is not None))
    try:
        stmt = select(
            AprimaListAppointmentTypeModel.appointmenttypeuid,
            AprimaListAppointmentTypeModel.name,
        ).where(AprimaListAppointmentTypeModel.appointmenttypeuid.in_(seen))
        result = await session.execute(stmt)
        rows = result.all()
    except ProgrammingError:
        return {}
    return {
        row.appointmenttypeuid: (row.name or row.appointmenttypeuid).strip() if row.name else row.appointmenttypeuid
        for row in rows
        if row.appointmenttypeuid is not None
    }
