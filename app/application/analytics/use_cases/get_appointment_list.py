"""Use case for appointment list with resolved status and type names from unused aprima tables."""

from __future__ import annotations

from datetime import date
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.analytics.dto.response import AppointmentListResponseDTO, AppointmentListItemDTO
from app.application.analytics.services.appointment_status_resolution import resolve_appointment_status_names
from app.application.analytics.services.appointment_type_resolution import resolve_appointment_type_names
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.db.models.aprema.appointment_report import AppointmentReportAcuronModel
from app.infrastructure.db.unit_of_work import get_current_session

from loguru import logger


class GetAppointmentListUseCase:
    """Returns appointment list with status_name and type_name resolved via aprima_list_appointment_status and aprima_list_appointment_type."""

    def __init__(self, unit_of_work: UnitOfWork, logger_instance=None):
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        limit: int = 200,
    ) -> AppointmentListResponseDTO:
        """Get appointments with resolved status and type names. Uses aprima_appointment, aprima_list_appointment_status, aprima_list_appointment_type."""
        try:
            async with self._unit_of_work:
                session = get_current_session()
                if not session:
                    raise RuntimeError("No active database session")

                conditions = []
                if start_date is not None:
                    conditions.append(AppointmentReportAcuronModel.startdatetime >= str(start_date))
                if end_date is not None:
                    conditions.append(AppointmentReportAcuronModel.startdatetime <= str(end_date))

                from sqlalchemy import and_
                where = and_(*conditions) if conditions else True
                stmt = (
                    select(AppointmentReportAcuronModel)
                    .where(where)
                    .order_by(AppointmentReportAcuronModel.startdatetime.desc().nullslast())
                    .limit(limit)
                )
                result = await session.execute(stmt)
                rows = result.scalars().all()

                status_uids = list({r.appointmentstatusuid for r in rows if r.appointmentstatusuid})
                type_uids = list({r.appointmenttypeuid for r in rows if r.appointmenttypeuid})
                status_map = await resolve_appointment_status_names(session, status_uids)
                type_map = await resolve_appointment_type_names(session, type_uids)

                appointments = [
                    AppointmentListItemDTO(
                        appointmentuid=r.appointmentuid,
                        startdatetime=r.startdatetime,
                        enddatetime=r.enddatetime,
                        status_name=status_map.get(r.appointmentstatusuid, r.appointmentstatusuid) if r.appointmentstatusuid else None,
                        type_name=type_map.get(r.appointmenttypeuid, r.appointmenttypeuid) if r.appointmenttypeuid else None,
                        provideruid=r.provideruid,
                        patientuid=r.patientuid,
                        servicesiteuid=r.servicesiteuid,
                    )
                    for r in rows
                ]
                return AppointmentListResponseDTO(appointments=appointments, total=len(appointments))

        except ProgrammingError as e:
            err = str(getattr(e, "orig", e) or e)
            if "does not exist" in err:
                self._logger.warning("Aprima appointment table not found; returning empty list. %s", err[:200])
                return AppointmentListResponseDTO(appointments=[], total=0)
            raise
        except Exception as e:
            self._logger.error("Error getting appointment list: %s", str(e), exc_info=True)
            raise
