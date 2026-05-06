"""Aprima table models for analytics."""

from .acuron_report import AcuronReportModel
from .appointment_report import AppointmentReportAcuronModel
from .charge_analysis import ChargeAnalysisAcuronModel
from .visit_excell import VisitExcellAcuronModel
from .service_site import ServiceSiteAcuronModel
from .patient_medication_history import PatientMedicationHistoryAcuronCleanModel
from .provider import AprimaProviderModel
from .provider_list_clean import ProviderListAcuronCleanModel
from .person import AprimaPersonModel
from .list_appointment_status import AprimaListAppointmentStatusModel
from .list_appointment_type import AprimaListAppointmentTypeModel
from .visit_diagnosis import AprimaVisitDiagnosisModel
from .waiting_list_report import WaitingListReportAcuronCleanModel

__all__ = [
    "AcuronReportModel",
    "AppointmentReportAcuronModel",
    "ChargeAnalysisAcuronModel",
    "VisitExcellAcuronModel",
    "ServiceSiteAcuronModel",
    "PatientMedicationHistoryAcuronCleanModel",
    "AprimaProviderModel",
    "ProviderListAcuronCleanModel",
    "AprimaPersonModel",
    "AprimaListAppointmentStatusModel",
    "AprimaListAppointmentTypeModel",
    "AprimaVisitDiagnosisModel",
    "WaitingListReportAcuronCleanModel",
]

