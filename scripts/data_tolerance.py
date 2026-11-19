"""Compare saved results with a rebuild, allowing for rounding that varies between platforms."""
from __future__ import annotations


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def differences(saved: object, rebuilt: object, tolerance: float, path: str = '') -> list[str]:
    """Every place the two results disagree by more than the tolerance."""
    if isinstance(saved, dict) and isinstance(rebuilt, dict) and saved.keys() == rebuilt.keys():
        return [found for key in saved
                for found in differences(saved[key], rebuilt[key], tolerance, f'{path}.{key}'.lstrip('.'))]
    if isinstance(saved, list) and isinstance(rebuilt, list) and len(saved) == len(rebuilt):
        return [found for index, (left, right) in enumerate(zip(saved, rebuilt))
                for found in differences(left, right, tolerance, f'{path}[{index}]')]
    if _is_number(saved) and _is_number(rebuilt) and abs(saved-rebuilt) <= tolerance:
        return []
    if type(saved) is type(rebuilt) and saved == rebuilt:
        return []
    return [f'{path}: saved {saved!r}, rebuilt {rebuilt!r}']
