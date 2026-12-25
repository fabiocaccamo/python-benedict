from __future__ import annotations

from collections.abc import (
    ItemsView,
    Iterator,
    KeysView,
    Mapping,
    MutableMapping,
    Reversible,
    ValuesView,
)
from typing import Any, Self, overload

from typing_extensions import TypeVar

from benedict.core.clone import clone as _clone

_K = TypeVar("_K", default=str)
_V = TypeVar("_V", default=Any)
_D = TypeVar("_D")


class BaseDict(dict[_K, _V]):
    _dict: dict[_K, _V] | None
    _frozen: bool

    # ids of mappings being unwrapped anywhere on the call stack, to detect
    # self-referential structures instead of recursing forever
    _unwrapping_ids: set[int] = set()

    @classmethod
    def _get_dict_or_value(cls, value: Any) -> Any:
        value = value.dict() if isinstance(value, cls) else value
        if isinstance(value, MutableMapping):
            value_id = id(value)
            if value_id in cls._unwrapping_ids:
                # it contains itself; unwind here before reaching code with no cycle
                # protection of its own
                raise ValueError(
                    "Cannot assign a dict that contains itself "
                    "(directly or indirectly): self-referential "
                    "(cyclic) structures are not supported."
                )
            cls._unwrapping_ids.add(value_id)
            try:
                for key in value.keys():
                    key_val = value[key]
                    if isinstance(key_val, cls):
                        key_val = cls._get_dict_or_value(value[key])
                        value[key] = key_val
            finally:
                cls._unwrapping_ids.discard(value_id)
        return value

    @staticmethod
    def _unwrap_dict(value: Any) -> Any:
        while isinstance(value, BaseDict) and value._dict is not None:
            value = value._dict
        return value

    @classmethod
    def _contains_reference(cls, value: Any, target: object) -> bool:
        seen: set[int] = set()
        stack: list[Any] = [value]
        while stack:
            current = cls._unwrap_dict(stack.pop())
            if current is target:
                return True
            current_id = id(current)
            if current_id in seen:
                continue
            seen.add(current_id)
            if isinstance(current, BaseDict):
                stack.extend(dict.values(current))
            elif isinstance(current, Mapping):
                stack.extend(current.values())
            elif isinstance(current, (list, tuple)):
                stack.extend(current)
        return False

    def __new__(cls, *args: Any, **kwargs: Any) -> Self:
        obj = super().__new__(cls)
        # bypass subclass __setattr__ (e.g. KeyattrDict) which may access _dict before it exists
        object.__setattr__(obj, "_dict", None)
        object.__setattr__(obj, "_frozen", False)
        return obj

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        if len(args) == 1 and isinstance(args[0], Mapping):
            # bypass subclass __setattr__ (e.g. KeyattrDict) which may treat _dict as a key
            d = self._get_dict_or_value(args[0])
            if kwargs and not isinstance(d, MutableMapping):
                d = dict(d)
            object.__setattr__(self, "_dict", d)
            super().__init__(d)
            if kwargs:
                self.update(kwargs)
            return
        super().__init__(*args, **kwargs)

    def __bool__(self) -> bool:
        if self._dict is not None:
            return bool(self._dict)
        return len(self.keys()) > 0

    def __contains__(self, o: object) -> bool:
        if self._dict is not None:
            return o in self._dict
        return super().__contains__(o)

    def __copy__(self) -> Self:
        return self.copy()

    def __deepcopy__(self, memo: dict[int, Any]) -> Self:
        obj = self.__class__()
        memo[id(self)] = obj
        for key, value in self.items():
            obj[_clone(key, memo=memo)] = _clone(value, memo=memo)
        if self._frozen:
            obj.freeze()
        return obj

    def __delitem__(self, key: _K) -> None:
        self._check_frozen()
        if self._dict is not None:
            del self._dict[key]
            return
        super().__delitem__(key)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, BaseDict) and other._dict is not None:
            other = other._dict
        if self._dict is not None:
            return self._dict == other
        return super().__eq__(other)

    def __getitem__(self, key: _K) -> _V:
        if self._dict is not None:
            return self._dict[key]
        return super().__getitem__(key)

    def __ior__(self, other: Any) -> Self:  # type: ignore[misc,override]
        self._check_frozen()
        if self._dict is not None:
            self._dict.__ior__(other)
            return self
        return super().__ior__(other)

    def __iter__(self) -> Iterator[_K]:
        if self._dict is not None:
            return iter(self._dict)
        return super().__iter__()

    def __len__(self) -> int:
        if self._dict is not None:
            return len(self._dict)
        return super().__len__()

    def __ne__(self, other: object) -> bool:
        if isinstance(other, BaseDict) and other._dict is not None:
            other = other._dict
        if self._dict is not None:
            return self._dict != other
        return super().__ne__(other)

    def __or__(self, other: dict[_K, _V]) -> dict[_K, _V]:  # type: ignore[override]
        if self._dict is not None:
            return self._dict.__or__(other)
        return super().__or__(other)

    def __repr__(self) -> str:
        if self._dict is not None:
            return repr(self._dict)
        return super().__repr__()

    def __reversed__(self) -> Iterator[_K]:
        if isinstance(self._dict, Reversible):
            return reversed(self._dict)
        return super().__reversed__()

    def __setitem__(self, key: _K, value: _V) -> None:
        self._check_frozen()
        value = self._get_dict_or_value(value)
        if self._dict is not None:
            if key in self._dict:
                target = self._dict[key]
                target_dict = self._unwrap_dict(target)
                if (
                    isinstance(target, dict)
                    and isinstance(target_dict, dict)
                    and isinstance(value, dict)
                ):
                    if target_dict is self._unwrap_dict(value):
                        # prevent clearing dict instance when assigning value to itself. fix #294
                        return
                    if not self._contains_reference(value, target_dict):
                        target.clear()
                        target.update(value)
                        return
            self._dict[key] = value
            return
        super().__setitem__(key, value)

    def __setstate__(self, state: Mapping[str, Any]) -> None:
        object.__setattr__(self, "_dict", state.get("_dict", None))
        object.__setattr__(self, "_frozen", state.get("_frozen", False))

    def __str__(self) -> str:
        if self._dict is not None:
            return str(self._dict)
        return super().__str__()

    def _check_frozen(self) -> None:
        if self._frozen:
            raise TypeError(
                f"{self.__class__.__name__!r} object is frozen and cannot be modified."
            )

    @property
    def frozen(self) -> bool:
        return self._frozen

    def freeze(self) -> Self:
        object.__setattr__(self, "_frozen", True)
        return self

    def unfreeze(self) -> Self:
        object.__setattr__(self, "_frozen", False)
        return self

    def clear(self) -> None:
        self._check_frozen()
        if self._dict is not None:
            self._dict.clear()
            return
        super().clear()

    def copy(self) -> Self:
        obj = self.__class__()
        for key, value in self.items():
            obj[key] = value
        if self._frozen:
            obj.freeze()
        return obj

    def dict(self) -> dict[_K, _V]:
        if self._dict is not None:
            return self._dict
        return self

    @overload
    def get(self, key: _K, default: None = None) -> _V | None: ...

    @overload
    def get(self, key: _K, default: _V) -> _V: ...

    @overload
    def get(self, key: _K, default: _D) -> _V | _D: ...

    def get(self, key: _K, default: Any = None) -> Any:
        if self._dict is not None:
            return self._dict.get(key, default)
        return super().get(key, default)

    def items(self) -> ItemsView[_K, _V]:  # type: ignore[override]
        if self._dict is not None:
            return self._dict.items()
        return super().items()

    def keys(self) -> KeysView[_K]:  # type: ignore[override]
        if self._dict is not None:
            return self._dict.keys()
        return super().keys()

    @overload
    def pop(self, key: _K) -> _V: ...

    @overload
    def pop(self, key: _K, default: _V, /) -> _V: ...

    @overload
    def pop(self, key: _K, default: _D, /) -> _V | _D: ...

    def pop(self, key: _K, *args: Any) -> Any:
        self._check_frozen()
        if self._dict is not None:
            return self._dict.pop(key, *args)
        return super().pop(key, *args)

    def popitem(self) -> tuple[_K, _V]:
        self._check_frozen()
        if self._dict is not None:
            return self._dict.popitem()
        return super().popitem()

    def setdefault(self, key: _K, default: _V | None = None) -> _V:
        self._check_frozen()
        if key in self:
            return self[key]
        default = self._get_dict_or_value(default)
        if self._dict is not None:
            return self._dict.setdefault(key, default)
        return super().setdefault(key, default)

    def update(self, other: Any = (), /, **kwargs: Any) -> None:
        self._check_frozen()
        other = self._get_dict_or_value(other)
        kwargs = self._get_dict_or_value(kwargs)
        if self._dict is not None:
            self._dict.update(other, **kwargs)
            return
        super().update(other, **kwargs)

    def values(self) -> ValuesView[_V]:  # type: ignore[override]
        if self._dict is not None:
            return self._dict.values()
        return super().values()
