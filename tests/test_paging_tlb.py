import pytest

from modules.paging_tlb import translate_address


def test_successful_translation():
    tlb = {}

    result = translate_address(
        245, 100, {0: 5, 1: 2, 2: 7}, tlb
    )

    assert result["page_number"] == 2
    assert result["offset"] == 45
    assert result["frame_number"] == 7
    assert result["physical_address"] == 745
    assert result["status"] == "SUCCESS"


def test_tlb_hit():
    tlb = {2: 7}

    result = translate_address(
        245, 100, {0: 5, 1: 2, 2: 7}, tlb
    )

    assert result["tlb_status"] == "HIT"
    assert result["physical_address"] == 745


def test_tlb_miss():
    tlb = {}

    result = translate_address(
        245, 100, {0: 5, 1: 2, 2: 7}, tlb
    )

    assert result["tlb_status"] == "MISS"
    assert 2 in tlb


def test_page_fault():
    tlb = {}

    result = translate_address(
        350, 100, {0: 5, 1: 2, 2: 7}, tlb
    )

    assert result["page_number"] == 3
    assert result["status"] == "PAGE FAULT"
    assert result["physical_address"] is None


def test_offset_boundary():
    tlb = {}

    result = translate_address(
        199, 100, {0: 5, 1: 2}, tlb
    )

    assert result["page_number"] == 1
    assert result["offset"] == 99
    assert result["physical_address"] == 299


def test_negative_address():
    with pytest.raises(ValueError):
        translate_address(
            -1, 100, {0: 5}, {}
        )


def test_zero_page_size():
    with pytest.raises(ValueError):
        translate_address(
            245, 0, {0: 5}, {}
        )


def test_tlb_fifo_replacement():
    tlb = {0: 5, 1: 2}

    result = translate_address(
        200, 100, {0: 5, 1: 2, 2: 7}, tlb,
        tlb_capacity=2
    )

    assert result["status"] == "SUCCESS"
    assert 0 not in tlb
    assert 1 in tlb
    assert 2 in tlb


def test_stale_tlb_entry_is_corrected():
    # TLB has an incorrect mapping: page 0 -> frame 9.
    # The correct page table mapping is page 0 -> frame 5.
    tlb = {0: 9}

    result = translate_address(
        50, 100, {0: 5}, tlb
    )

    assert result["tlb_status"] == "MISS"
    assert result["frame_number"] == 5
    assert result["physical_address"] == 550
    assert tlb[0] == 5
    assert any("STALE TLB ENTRY" in item for item in result["trace"])


def test_zero_tlb_capacity_does_not_cache_mapping():
    tlb = {}

    result = translate_address(
        245, 100, {0: 5, 1: 2, 2: 7},
        tlb, tlb_capacity=0
    )

    assert result["status"] == "SUCCESS"
    assert result["physical_address"] == 745
    assert tlb == {}