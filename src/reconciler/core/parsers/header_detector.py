from __future__ import annotations

from reconciler.core.domain.entities import Sheet


class HeaderDetector:
    def detect(self, sheet: Sheet) -> int | None:
        """Return the row index of the header row, or None if undetermined."""
        rows: dict[int, list[object]] = {}
        for cell in sheet.raw_cells:
            rows.setdefault(cell.position.row, []).append(cell.value)

        if not rows:
            return None

        sorted_indices = sorted(rows)

        first_data_row = next((idx for idx in sorted_indices if _has_numeric(rows[idx])), None)

        if first_data_row is None:
            # No numeric rows — header is the first non-empty mostly-string row
            for idx in sorted_indices:
                non_null = [v for v in rows[idx] if v is not None]
                if non_null and _majority_strings(non_null):
                    return idx
            return None

        # Header is the last mostly-string row before the first numeric row
        candidate: int | None = None
        for idx in sorted_indices:
            if idx >= first_data_row:
                break
            non_null = [v for v in rows[idx] if v is not None]
            if non_null and _majority_strings(non_null):
                candidate = idx

        return candidate


def _has_numeric(values: list[object]) -> bool:
    return any(_is_numeric(v) for v in values)


def _is_numeric(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _majority_strings(non_null: list[object]) -> bool:
    string_count = sum(1 for v in non_null if isinstance(v, str))
    return string_count > len(non_null) / 2
