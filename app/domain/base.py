from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    PrivateAttr,
    ValidationError,
    field_validator,
)


class DashdocBaseModel(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    _last_known_saved_values: Self | None = PrivateAttr(default=None)

    @field_validator("*", mode="wrap")
    @classmethod
    def extract_single_element_list(cls, v: Any, handler, info):
        """Sometimes we receive values wrapped in a single-element list,
        e.g. when using multipart format.

        We need to be able to handle such requests in each case.
        """
        try:
            # First try normal validation
            return handler(v)
        except ValidationError:
            # Check if value is list with exactly one element
            if isinstance(v, Sequence) and len(v) == 1:
                # Retry validation with the single element
                return handler(v[0])
            raise  # if it still fails, raise the original error

    def set_known_saved_values_to_current(self) -> None:
        """
        ***For repository use only***
        Update the last known saved values to the current model state
        """
        self._last_known_saved_values = self.model_copy(deep=True)  # type: ignore[invalid-assignment]

    @property
    def last_known_saved_values(self) -> Self | None:
        """ "
        ***For repository use only***
        return the last known saved values
        """
        return self._last_known_saved_values  # type: ignore[invalid-return-type]

    def model_copy_deep_update(self, nested_update: dict[str, Any]) -> Self:
        """
        Equivalent to `model_copy(deep=True, update=nested_update)` except it will
        recursively update nested models from dicts in the `nested_update` param.
        Nested models need to be `DashdocBaseModel`s.
        """
        pydantic_updates = {}
        for key, update in nested_update.items():
            value = getattr(self, key)
            if isinstance(update, dict):
                assert isinstance(value, DashdocBaseModel)
                pydantic_updates[key] = value.model_copy_deep_update(update)
            else:
                pydantic_updates[key] = update

        return self.model_copy(
            deep=True,
            update=pydantic_updates,
        )


class DashdocFrozenBaseModel(DashdocBaseModel):
    """
    Dashdoc base model for data that should not be modified
    """

    model_config = ConfigDict(validate_assignment=True, frozen=True)


class EventSourcedAggregate(DashdocBaseModel, ABC):
    """
    Base class for event-sourced aggregates.

    Subclasses must implement `_apply(event)` for state mutation.
    Commands should call `_record(event)` instead of `_apply` directly.
    """

    _version: int = PrivateAttr(default=0)
    _pending_events: list[Any] = PrivateAttr(default_factory=list)

    @abstractmethod
    def _apply(self, event: Any) -> None: ...

    def record(self, event: Any) -> None:
        """Apply an event, track it as pending, and increment the version."""
        self._apply(event)
        self._pending_events.append(event)
        self._version += 1

    @classmethod
    def reconstitute(cls, events: list[Any], **kwargs: Any) -> Self:
        """Rebuild aggregate state by replaying a list of stored events."""
        instance = cls(**kwargs)
        for event in events:
            instance._apply(event)
            instance._version += 1
        return instance
