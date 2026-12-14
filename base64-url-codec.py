"""18-base64-url-codec.py — Python port of the JavaScript codec.

RFC 4648 Base64 encoder/decoder written from scratch (bit packing by hand —
the stdlib ``base64`` module is deliberately not used in the codec itself),
plus the URL-safe variant (RFC 4648 section 5) using ``-``/``_`` and optional
padding removal. Strict decoding rejects bad padding and stray characters.

Run with:  python 20-unique-codes/18-base64-url-codec.py
Standard library only (``sys``, for UTF-8 console output).
"""

import sys

STANDARD_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
URL_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"


def encode_bytes(data: bytes, alphabet: str, padding: bool = True) -> str:
    """Encode bytes to Base64 with a chosen alphabet.

    Args:
        data: Raw bytes.
        alphabet: 64-character alphabet.
        padding: Emit ``=`` padding (default True; URL-safe callers often
            pass False).

    Returns:
        Base64 text.
    """
    output: list[str] = []
    for i in range(0, len(data), 3):
        chunk = data[i:i + 3]
        b0 = chunk[0]
        b1 = chunk[1] if len(chunk) > 1 else 0
        b2 = chunk[2] if len(chunk) > 2 else 0
        output.append(alphabet[b0 >> 2])
        output.append(alphabet[((b0 & 0x03) << 4) | (b1 >> 4)])
        output.append(alphabet[((b1 & 0x0F) << 2) | (b2 >> 6)] if len(chunk) > 1 else "=")
        output.append(alphabet[b2 & 0x3F] if len(chunk) > 2 else "=")
    encoded = "".join(output)
    return encoded if padding else encoded.rstrip("=")


def decode_bytes(text: str, alphabet: str) -> bytes:
    """Decode Base64 text with a chosen alphabet, validating padding strictly.

    Args:
        text: Base64 input (whitespace ignored).
        alphabet: 64-character alphabet.

    Returns:
        Decoded bytes.

    Raises:
        TypeError: If ``text`` is not a string.
        ValueError: On invalid length, misplaced/excess padding, or bad chars.
    """
    if not isinstance(text, str):
        raise TypeError("input must be a string")
    clean = "".join(text.split())
    pad_index = clean.find("=")
    data = clean if pad_index == -1 else clean[:pad_index]
    padding = "" if pad_index == -1 else clean[pad_index:]
    if padding.strip("="):
        raise ValueError("Base64 padding may only appear at the end")
    if len(data) % 4 == 1:
        raise ValueError("invalid Base64 length (mod 4 == 1)")
    if pad_index != -1 and len(clean) % 4 != 0:
        raise ValueError("padded Base64 length must be a multiple of 4")
    if pad_index != -1:
        if len(padding) > 2:
            raise ValueError("too much Base64 padding")
        if not data and padding:
            raise ValueError("padding without data")
        remainder = len(data) % 4
        if remainder == 0 and padding:
            raise ValueError("unexpected padding after complete quantum")
        if remainder != 0 and len(padding) != 4 - remainder:
            raise ValueError("incorrect Base64 padding length")
    lookup = {ch: i for i, ch in enumerate(alphabet)}
    sextets = []
    for ch in data:
        if ch not in lookup:
            raise ValueError(f"invalid Base64 character: {ch!r}")
        sextets.append(lookup[ch])
    output = bytearray()
    for i in range(0, len(sextets), 4):
        chunk = (sextets[i:i + 4] + [0, 0, 0])[:4]
        output.append((chunk[0] << 2) | (chunk[1] >> 4))
        if len(sextets) - i > 2:
            output.append(((chunk[1] & 0x0F) << 4) | (chunk[2] >> 2))
        if len(sextets) - i > 3:
            output.append(((chunk[2] & 0x03) << 6) | chunk[3])
    return bytes(output)


def encode_base64(text: str) -> str:
    """Encode a UTF-8 string with standard Base64.

    Args:
        text: String to encode.

    Returns:
        Standard Base64 with padding.
    """
    return encode_bytes(text.encode("utf-8"), STANDARD_ALPHABET)


def decode_base64(base64_text: str) -> str:
    """Decode standard Base64 back to a UTF-8 string.

    Args:
        base64_text: Standard Base64 text.

    Returns:
        Decoded string.
    """
    return decode_bytes(base64_text, STANDARD_ALPHABET).decode("utf-8")


def encode_base64url(text: str) -> str:
    """Encode a UTF-8 string with URL-safe Base64 (no padding, JWT-style).

    Args:
        text: String to encode.

    Returns:
        URL-safe Base64 without padding.
    """
    return encode_bytes(text.encode("utf-8"), URL_ALPHABET, padding=False)


def decode_base64url(base64url_text: str) -> str:
    """Decode URL-safe Base64 (padded or unpadded) to a UTF-8 string.

    Standard ``+``/``/`` characters are also accepted (translated first).

    Args:
        base64url_text: URL-safe Base64 text.

    Returns:
        Decoded string.
    """
    if not isinstance(base64url_text, str):
        raise TypeError("input must be a string")
    translated = base64url_text.replace("+", "-").replace("/", "_")
    return decode_bytes(translated, URL_ALPHABET).decode("utf-8")


def main() -> None:
    """Demo entry point, run when executed as a script."""
    sys.stdout.reconfigure(encoding="utf-8")  # unicode samples on Windows consoles
    samples = ["", "f", "fo", "foo", "Hello, World!",
               "The quick brown fox jumps over the lazy dog", "héllo wörld ✓"]
    print("=== RFC 4648 test vectors ===")
    for sample in samples:
        encoded = encode_base64(sample)
        url_encoded = encode_base64url(sample)
        ok = (decode_base64(encoded) == sample
              and (sample == "" or decode_base64url(url_encoded) == sample))
        print(f"{sample!r:52} -> {encoded:28} (url-safe: {url_encoded}) round-trip:{ok}")
    tricky = bytes([0xFB, 0xFF, 0xFE])
    print(f"\nBytes FB FF FE: standard={encode_bytes(tricky, STANDARD_ALPHABET)} "
          f"url-safe={encode_bytes(tricky, URL_ALPHABET, padding=False)}")
    try:
        decode_base64("!!!not base64!!!")
        print("ERROR: invalid input was accepted")
    except ValueError as err:
        print(f"Invalid input correctly rejected: {err}")


if __name__ == "__main__":
    main()
