"""Runtime microphone permission helpers."""


def microphone_granted() -> bool:
    try:
        from android.permissions import check_permission, Permission
        return bool(check_permission(Permission.RECORD_AUDIO))
    except ImportError:
        return True


def request_microphone(callback) -> None:
    try:
        from android.permissions import request_permissions, Permission
    except ImportError:
        callback(True)
        return
    request_permissions([Permission.RECORD_AUDIO],
                        lambda permissions, grants: callback(
                            bool(grants) and all(grants)))
