
import pytest

from modules.page_replacement import simulate_page_replacement


@pytest.mark.parametrize(
    "algorithm",
    ["FIFO", "LRU", "OPTIMAL", "CLOCK"]
)
def test_all_algorithms_run(algorithm):
    references = [1, 2, 3, 1, 2, 4]

    result = simulate_page_replacement(
        references, 3, algorithm
    )

    assert len(result["trace"]) == len(references)
    assert result["total_hits"] + result["total_faults"] == len(references)


def test_fifo_page_fault_count():
    references = [1, 2, 3, 1, 2, 4]

    result = simulate_page_replacement(
        references, 3, "FIFO"
    )

    assert result["total_faults"] == 4
    assert result["total_hits"] == 2


def test_invalid_frame_count():
    with pytest.raises((ValueError, TypeError)):
        simulate_page_replacement([1, 2, 3], 0, "FIFO")
