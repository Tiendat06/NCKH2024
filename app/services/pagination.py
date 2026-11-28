def paginate(items, pages, per_page):
    """Cắt một trang (pages tính từ 1) và tổng số trang."""
    start = (pages - 1) * per_page
    total_pages = (len(items) + per_page - 1) // per_page
    return items[start: start + per_page], total_pages
