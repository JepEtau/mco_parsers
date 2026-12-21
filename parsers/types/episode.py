


def ep_key(value: int | str) -> str | None:
    if isinstance(value, int):
        return None if value == 0 else f"ep{value:02}"
    return value



def ep_no(key: str) -> int:
    return int(key[2:])
