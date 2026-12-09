"""Утилиты нормализации российских номеров телефонов."""

from __future__ import annotations

import re

# Поиск телефонных номеров РФ в произвольном тексте:
# допускается префикс +7 / 007 / 8 / 7 и 10 цифр с любыми разделителями
# либо 10 цифр без кода страны, начинающиеся с 3, 4, 8 или 9.
_PHONE_CANDIDATE_RE = re.compile(
    r"(?<!\d)(?:(?:\+?7|007|8)[\s().\-_/\u2013\u2014]*)(?:\d[\s().\-_/\u2013\u2014]*){10}(?!\d)"
    r"|(?<!\d)(?:[3489][\s().\-_/\u2013\u2014]*(?:\d[\s().\-_/\u2013\u2014]*){9})(?!\d)"
)

# Допустимые первые цифры для 10-значных российских номеров (мобильные и городские коды).
_VALID_10_DIGIT_PREFIXES = ("3", "4", "8", "9")


def normalize_digits_to_ru_8(digits: str) -> str | None:
    """Приводит строку только из цифр к формату '8XXXXXXXXXX', если это корректный номер РФ."""
    # Международный набор 007XXXXXXXXXX -> 7XXXXXXXXXX.
    if len(digits) == 13 and digits.startswith("007"):
        digits = "7" + digits[3:]

    # Полный 11-значный номер, начинающийся с 7 или 8.
    if len(digits) == 11 and digits[0] in ("7", "8"):
        return "8" + digits[1:]

    # 10-значный номер без кода страны: добавляем ведущую 8.
    if len(digits) == 10 and digits[0] in _VALID_10_DIGIT_PREFIXES:
        return "8" + digits

    return None


def normalize_single_phone(raw: str) -> str | None:
    """Нормализует одиночный номер телефона в формат '8XXXXXXXXXX'.

    Возвращает None, если строка не соответствует российскому 10/11-значному номеру.
    """
    stripped = raw.strip()
    if not stripped:
        return None

    # Оставляем только цифры, убирая скобки, дефисы, пробелы и префикс '+'.
    digits = re.sub(r"\D", "", stripped)
    return normalize_digits_to_ru_8(digits)


def to_plus7(phone_8: str) -> str:
    """Преобразует номер формата '8XXXXXXXXXX' в международный формат '+7XXXXXXXXXX'."""
    if len(phone_8) == 11 and phone_8.startswith("8"):
        return "+7" + phone_8[1:]
    return phone_8


def extract_ru_phones(text: str) -> list[str]:
    """Извлекает и нормализует российские номера телефонов из произвольного текста.

    Сохраняет исходный порядок номеров и удаляет дубликаты.
    """
    if not text or not text.strip():
        return []

    # Быстрый путь для одиночного номера в строке (включая ссылки tel:/wa.me/t.me и нестандартные разделители).
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) == 1:
        single = normalize_single_phone(lines[0])
        if single is not None:
            return [single]

    results: list[str] = []
    seen: set[str] = set()

    for match in _PHONE_CANDIDATE_RE.finditer(text):
        normalized = normalize_single_phone(match.group(0))
        if normalized and normalized not in seen:
            seen.add(normalized)
            results.append(normalized)

    return results
