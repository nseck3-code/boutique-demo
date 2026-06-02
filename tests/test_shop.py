"""Tests for the shop module."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shop import calculate_total


def test_calculate_total_no_discount():
    assert calculate_total([10, 20, 30]) == 60


def test_calculate_total_with_discount():
    assert calculate_total([100], discount=10) == 90


def test_calculate_total_empty():
    assert calculate_total([]) == 0
