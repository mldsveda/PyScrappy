"""Tests for pyscrappy.generic.pagination."""

from bs4 import BeautifulSoup

from pyscrappy.generic.pagination import (
    _extract_page_number,
    _find_page_number_links,
    find_next_page_url,
    next_unvisited_page,
)


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


class TestFindNextPageUrl:
    def test_link_rel_next(self):
        soup = _soup('<html><head><link rel="next" href="/page/2"></head></html>')
        result = find_next_page_url(soup, "https://example.com/page/1")
        assert result == "https://example.com/page/2"

    def test_next_text_link(self):
        soup = _soup('<html><body><a href="/page/2">Next</a></body></html>')
        result = find_next_page_url(soup, "https://example.com/page/1")
        assert result == "https://example.com/page/2"

    def test_next_arrow_link(self):
        soup = _soup('<html><body><a href="/page/2">></a></body></html>')
        result = find_next_page_url(soup, "https://example.com/page/1")
        assert result == "https://example.com/page/2"

    def test_next_double_arrow(self):
        soup = _soup('<html><body><a href="/page/2">\u00bb</a></body></html>')
        result = find_next_page_url(soup, "https://example.com/page/1")
        assert result == "https://example.com/page/2"

    def test_next_page_text(self):
        soup = _soup('<html><body><a href="?page=2">Next Page</a></body></html>')
        result = find_next_page_url(soup, "https://example.com?page=1")
        assert result == "https://example.com?page=2"

    def test_aria_label_next(self):
        soup = _soup('<html><body><a href="/p/2" aria-label="Next page">2</a></body></html>')
        result = find_next_page_url(soup, "https://example.com/p/1")
        assert result is not None

    def test_next_class_with_page_url(self):
        soup = _soup('<html><body><a href="?page=3" class="next-btn">3</a></body></html>')
        result = find_next_page_url(soup, "https://example.com?page=2")
        assert result == "https://example.com?page=3"

    def test_numbered_pagination(self):
        soup = _soup(
            "<html><body>"
            '<a href="?page=1">1</a>'
            '<a href="?page=2">2</a>'
            '<a href="?page=3">3</a>'
            "</body></html>"
        )
        result = find_next_page_url(soup, "https://example.com?page=2")
        assert result == "https://example.com?page=3"

    def test_no_next_page(self):
        soup = _soup('<html><body><a href="/about">About</a></body></html>')
        result = find_next_page_url(soup, "https://example.com/page/5")
        assert result is None

    def test_load_more_text(self):
        soup = _soup('<html><body><a href="?page=2">Load More</a></body></html>')
        result = find_next_page_url(soup, "https://example.com?page=1")
        assert result == "https://example.com?page=2"

    def test_numbered_pagination_offset_param(self):
        soup = _soup(
            "<html><body>"
            '<a href="?offset=1">1</a>'
            '<a href="?offset=2">2</a>'
            '<a href="?offset=3">3</a>'
            "</body></html>"
        )
        result = find_next_page_url(soup, "https://example.com?offset=2")
        assert result == "https://example.com?offset=3"

    def test_numbered_pagination_start_param(self):
        soup = _soup(
            "<html><body>"
            '<a href="?start=1">1</a>'
            '<a href="?start=2">2</a>'
            '<a href="?start=3">3</a>'
            "</body></html>"
        )
        result = find_next_page_url(soup, "https://example.com?start=1")
        assert result == "https://example.com?start=2"

    def test_numbered_pagination_p_path(self):
        soup = _soup(
            '<html><body><a href="/p/1">1</a><a href="/p/2">2</a><a href="/p/3">3</a></body></html>'
        )
        result = find_next_page_url(soup, "https://example.com/p/1")
        assert result == "https://example.com/p/2"

    # -- #187: page 1 is usually the bare URL, with no page token to step from --

    def test_numbered_pagination_from_bare_first_page(self):
        """Page 1 carries no ?page= token, so there is nothing to step from. The
        lowest forward link (2) is the next page; previously this returned None
        and the crawl silently stopped after one page."""
        soup = _soup('<html><body><a href="?page=2">2</a><a href="?page=3">3</a></body></html>')
        result = find_next_page_url(soup, "https://example.com/list")
        assert result == "https://example.com/list?page=2"

    def test_bare_first_page_offset_style_uses_lowest_link(self):
        """An offset-style site's page 1 is also bare, and its step (20) cannot be
        inferred from a URL with no offset in it, so the lowest forward link wins."""
        soup = _soup('<html><body><a href="?start=20">2</a><a href="?start=40">3</a></body></html>')
        result = find_next_page_url(soup, "https://example.com/list")
        assert result == "https://example.com/list?start=20"

    def test_bare_first_page_picks_lowest_when_links_unordered(self):
        soup = _soup('<html><body><a href="?page=3">3</a><a href="?page=2">2</a></body></html>')
        result = find_next_page_url(soup, "https://example.com/list")
        assert result == "https://example.com/list?page=2"

    def test_bare_first_page_with_only_page_one_link_returns_none(self):
        """Nothing to advance to: must not loop back onto page 1."""
        soup = _soup('<html><body><a href="?page=1">1</a></body></html>')
        assert find_next_page_url(soup, "https://example.com/list") is None


class TestExtractPageNumber:
    def test_page_param(self):
        assert _extract_page_number("https://example.com?page=3") == 3

    def test_p_param(self):
        assert _extract_page_number("https://example.com?p=5") == 5

    def test_pg_param(self):
        assert _extract_page_number("https://example.com?pg=10") == 10

    def test_page_path(self):
        assert _extract_page_number("https://example.com/page/7") == 7

    def test_offset_param(self):
        assert _extract_page_number("https://example.com?offset=4") == 4

    def test_start_param(self):
        assert _extract_page_number("https://example.com?start=6") == 6

    def test_p_path(self):
        assert _extract_page_number("https://example.com/p/8") == 8

    def test_no_page_number(self):
        assert _extract_page_number("https://example.com/about") is None

    def test_page_param_with_other_params(self):
        assert _extract_page_number("https://example.com?q=test&page=2&sort=new") == 2


class TestFindPageNumberLinks:
    def test_finds_pagination_links(self):
        soup = _soup(
            "<html><body>"
            '<a href="?page=1">1</a>'
            '<a href="?page=2">2</a>'
            '<a href="?page=3">3</a>'
            "</body></html>"
        )
        result = _find_page_number_links(soup, "https://example.com")
        assert len(result) == 3
        assert result[0] == (1, "https://example.com?page=1")
        assert result[2] == (3, "https://example.com?page=3")

    def test_ignores_non_pagination_links(self):
        soup = _soup('<html><body><a href="/about">About</a><a href="?page=2">2</a></body></html>')
        result = _find_page_number_links(soup, "https://example.com")
        assert len(result) == 1

    def test_empty_page(self):
        soup = _soup("<html><body></body></html>")
        result = _find_page_number_links(soup, "https://example.com")
        assert result == []


class TestNextUnvisitedPage:
    def test_returns_the_next_url_when_it_is_new(self):
        result = next_unvisited_page("https://example.com/page/2", ["https://example.com/page/1"])
        assert result == "https://example.com/page/2"

    def test_returns_none_for_an_already_visited_url(self):
        result = next_unvisited_page("https://example.com/page/1", ["https://example.com/page/1"])
        assert result is None

    def test_returns_none_when_there_is_no_next_url(self):
        assert next_unvisited_page(None, ["https://example.com/page/1"]) is None

    def test_returns_none_when_nothing_was_visited_yet_and_there_is_no_next_url(self):
        assert next_unvisited_page(None, []) is None
