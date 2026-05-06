from __future__ import annotations

from sqlalchemy.exc import InvalidRequestError


class BaseReprMixin:
    """
    Safe, minimal repr mixin.
    Models can override __repr_fields__ and __repr_max_length__.
    """

    __repr_fields__ = ("id",)
    __repr_max_length__ = 80

    def __repr__(self):
        cls_name = self.__class__.__name__
        fields = []

        for field in self.__repr_fields__:
            try:
                value = getattr(self, field)
            except (AttributeError, InvalidRequestError):
                value = "<unavailable>"

            value_str = str(value)

            if len(value_str) > self.__repr_max_length__:
                value_str = value_str[: self.__repr_max_length__] + "..."

            fields.append(f"{field}={value_str}")

        return f"<{cls_name} {' '.join(fields)}>"
