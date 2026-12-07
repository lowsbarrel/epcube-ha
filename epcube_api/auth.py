from __future__ import annotations

import base64
import json
import uuid
from dataclasses import dataclass
from io import BytesIO
from typing import TYPE_CHECKING, Any

from .exceptions import (
    EpCubeCaptchaError,
    EpCubeConnectionError,
    EpCubeError,
    EpCubeLoginError,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from cv2.typing import MatLike

    from .client import EpCubeAsyncClient
# The piece only slides horizontally, so y is a constant the server does not verify.
_FIXED_Y = 5.0


@dataclass(slots=True)
class Solution:
    client_uid: str
    token: str
    point_json: str
    verification: str
    confidence: float
    x: float


def solve_challenge(rep_data: dict[str, Any]) -> Solution:
    try:
        import cv2  # noqa: PLC0415
        import numpy as np  # noqa: PLC0415
        from Crypto.Cipher import AES  # noqa: PLC0415
        from Crypto.Util.Padding import pad  # noqa: PLC0415
        from PIL import Image  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover - depends on install extras
        msg = (
            "signing in needs the login extra: uv sync --extra login "
            "(OpenCV, NumPy, Pillow, PyCryptodome)"
        )
        raise EpCubeError(msg) from exc

    required = ("originalImageBase64", "jigsawImageBase64", "secretKey", "token")
    missing = [key for key in required if not rep_data.get(key)]
    if missing:
        msg = f"challenge missing {', '.join(missing)}"
        raise EpCubeCaptchaError(msg)

    def decode(field: str) -> MatLike:
        raw = base64.b64decode(rep_data[field])
        image = Image.open(BytesIO(raw))
        return cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

    background = cv2.cvtColor(decode("originalImageBase64"), cv2.COLOR_BGR2GRAY)
    piece = cv2.cvtColor(decode("jigsawImageBase64"), cv2.COLOR_BGR2GRAY)
    # The pair can arrive swapped or shadow-tall; matchTemplate needs the piece smaller and fitting.
    if piece.size > background.size:
        background, piece = piece, background
    piece = piece[: background.shape[0], : background.shape[1]]

    match = cv2.matchTemplate(background, piece, cv2.TM_CCOEFF_NORMED)
    _, confidence, _, location = cv2.minMaxLoc(match)
    x = float(location[0])

    secret_key: str = rep_data["secretKey"]
    challenge_token: str = rep_data["token"]

    def encrypt(plaintext: bytes) -> str:
        cipher = AES.new(secret_key.encode("utf-8"), AES.MODE_ECB)
        return base64.b64encode(cipher.encrypt(pad(plaintext, AES.block_size))).decode()

    point = json.dumps({"x": x, "y": _FIXED_Y}, separators=(",", ":"))
    return Solution(
        client_uid=str(uuid.uuid4()),
        token=challenge_token,
        point_json=encrypt(point.encode("utf-8")),
        verification=encrypt(f"{challenge_token}---{point}".encode()),
        confidence=float(confidence),
        x=x,
    )


def _rep_data(payload: object) -> dict[str, Any]:
    if not isinstance(payload, dict):
        msg = f"unexpected challenge response: {payload!r}"
        raise EpCubeCaptchaError(msg)
    rep = payload.get("repData")
    if not isinstance(rep, dict):
        msg = "challenge response carried no repData"
        raise EpCubeCaptchaError(msg)
    return rep


def _accepted(payload: object) -> bool:
    rep = payload.get("repData") if isinstance(payload, dict) else None
    return isinstance(rep, dict) and bool(rep.get("result"))


def _token_from(payload: object) -> str:
    if isinstance(payload, dict) and payload.get("token"):
        return str(payload["token"])
    msg = (
        "credentials rejected; check the email, the password, and that the "
        "account really lives on this region's cluster"
    )
    raise EpCubeLoginError(msg)


async def async_login(
    client: EpCubeAsyncClient,
    username: str,
    password: str,
    *,
    attempts: int = 5,
    on_attempt: Callable[[str], None] | None = None,
) -> str:
    last: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            solution = solve_challenge(_rep_data(await client.public.captcha(str(uuid.uuid4()))))
            accepted = _accepted(
                await client.public.verify_captcha(
                    solution.client_uid, solution.token, solution.point_json
                )
            )
            if on_attempt:
                on_attempt(
                    f"attempt {attempt}/{attempts}: x={solution.x:.0f} "
                    f"confidence={solution.confidence:.2f} -> "
                    f"{'accepted' if accepted else 'rejected'}"
                )
            if not accepted:
                last = EpCubeCaptchaError("puzzle rejected")
                continue
            return _token_from(await client.public.login(username, password, solution.verification))
        except EpCubeLoginError:
            raise
        except EpCubeConnectionError:
            raise
        except (EpCubeError, KeyError, ValueError) as exc:
            last = exc
            if on_attempt:
                on_attempt(f"attempt {attempt}/{attempts} failed: {exc}")
    msg = f"gave up after {attempts} attempts: {last}"
    raise EpCubeCaptchaError(msg)
