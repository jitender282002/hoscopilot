from __future__ import annotations

from typing import Any, Callable

from dependency_injector.wiring import inject, Provide
from fastapi import Depends

from app.bootstrap.application import ApplicationContainer


def _provide_use_case(use_case_name: str) -> Callable:
    @inject
    async def provider(
        container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
    ) -> Any:
        use_case_factory = getattr(container.org_roles, use_case_name, None)
        if use_case_factory is None:
            raise ValueError(f"No such use case: {use_case_name}")
        return use_case_factory()

    provider.__name__ = f"{use_case_name}_provider"
    return provider


list_org_roles_use_case = _provide_use_case("list_org_roles_use_case")
get_org_role_use_case = _provide_use_case("get_org_role_use_case")
create_org_role_use_case = _provide_use_case("create_org_role_use_case")
update_org_role_use_case = _provide_use_case("update_org_role_use_case")
delete_org_role_use_case = _provide_use_case("delete_org_role_use_case")
