import time

import pytest

from reconciler.core.matching.similarity import find_similar


class TestFindSimilar:
    def test_exact_duplicates_grouped(self) -> None:
        groups = find_similar(["Alice", "Alice", "Bob"])
        assert any("Alice" in g and len(g) >= 2 for g in groups)

    def test_typo_grouped(self) -> None:
        # "Maira" is one char off from "Maria" — should be similar
        groups = find_similar(["Maria Silva", "Maira Silva", "Pedro"])
        assert any(len(g) >= 2 for g in groups)

    def test_clearly_different_not_grouped(self) -> None:
        # "Pedro" and "Alice" should not be in the same group
        groups = find_similar(["Pedro", "Alice"])
        # No group contains both names
        for group in groups:
            assert not ("Pedro" in group and "Alice" in group)

    def test_empty_list_returns_empty(self) -> None:
        assert find_similar([]) == []

    def test_single_element_returns_empty(self) -> None:
        assert find_similar(["Alice"]) == []

    def test_all_unique_high_threshold_returns_empty(self) -> None:
        groups = find_similar(["Alice", "Bob", "Carol"], threshold=100)
        assert groups == []

    def test_threshold_zero_groups_everything(self) -> None:
        groups = find_similar(["Alice", "Bob", "Carol"], threshold=0)
        # Every pair is similar at threshold 0
        total_in_groups = sum(len(g) for g in groups)
        assert total_in_groups >= 2

    def test_default_threshold_reasonable(self) -> None:
        # Default threshold should catch obvious typos
        groups = find_similar(["Maria", "Maria"])
        assert len(groups) >= 1

    def test_returns_list_of_lists(self) -> None:
        groups = find_similar(["Alice", "Alice"])
        assert isinstance(groups, list)
        assert all(isinstance(g, list) for g in groups)

    def test_groups_contain_strings(self) -> None:
        groups = find_similar(["Alice", "Alice"])
        for group in groups:
            assert all(isinstance(s, str) for s in group)

    @pytest.mark.slow
    def test_performance_1000_strings_under_one_second(self) -> None:
        values = [f"Name {i}" for i in range(1000)]
        start = time.monotonic()
        find_similar(values)
        elapsed = time.monotonic() - start
        assert elapsed < 1.0, f"find_similar took {elapsed:.2f}s (limit: 1s)"


class TestSimilarityValidator:
    def test_similar_values_detected(self) -> None:
        from reconciler.core.domain.entities import Cell, Column, Table
        from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
        from reconciler.core.validators.similarity import SimilarityValidator

        cells = tuple(
            Cell(position=CellPosition(row=i, col=0), value=v)
            for i, v in enumerate(["Maria Silva", "Maira Silva", "Pedro"])
        )
        col = Column(id=ColumnId("Name"), cells=cells)
        table = Table(id=TableId("t1"), columns=(col,))
        issues = SimilarityValidator().validate(table)
        assert len(issues) > 0

    def test_clearly_different_no_issues(self) -> None:
        from reconciler.core.domain.entities import Cell, Column, Table
        from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
        from reconciler.core.validators.similarity import SimilarityValidator

        cells = tuple(
            Cell(position=CellPosition(row=i, col=0), value=v)
            for i, v in enumerate(["Alice", "Bob", "Carol"])
        )
        col = Column(id=ColumnId("Name"), cells=cells)
        table = Table(id=TableId("t1"), columns=(col,))
        issues = SimilarityValidator().validate(table)
        assert issues == []

    def test_non_string_cells_skipped(self) -> None:
        from reconciler.core.domain.entities import Cell, Column, Table
        from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
        from reconciler.core.validators.similarity import SimilarityValidator

        cells = tuple(
            Cell(position=CellPosition(row=i, col=0), value=v) for i, v in enumerate([1, 2, 3])
        )
        col = Column(id=ColumnId("Score"), cells=cells)
        table = Table(id=TableId("t1"), columns=(col,))
        issues = SimilarityValidator().validate(table)
        assert issues == []

    def test_never_raises(self) -> None:
        from reconciler.core.domain.entities import Cell, Column, Table
        from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
        from reconciler.core.validators.similarity import SimilarityValidator

        cells = tuple(
            Cell(position=CellPosition(row=i, col=0), value=v)
            for i, v in enumerate([object(), None, "ok"])
        )
        col = Column(id=ColumnId("X"), cells=cells)
        table = Table(id=TableId("t1"), columns=(col,))
        issues = SimilarityValidator().validate(table)
        assert isinstance(issues, list)
