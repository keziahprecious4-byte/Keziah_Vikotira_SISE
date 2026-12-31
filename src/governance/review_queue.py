"""Pattern 3: human review queue (AI Act Art 14, GDPR Art 22).
Rule: an item only leaves the queue when a named person gives a written reason.
(Person A owns this pattern. This is a small version so the loop runs; replace it with hers.)"""


class ReviewItem:
    def __init__(self, feature, payload, reason):
        self.feature, self.payload, self.reason = feature, payload, reason
        self.status, self.reviewer, self.review_reason = "pending", "", ""


class ReviewQueue:
    def __init__(self):
        self.items = []

    def submit(self, feature, payload, reason):
        item = ReviewItem(feature, payload, reason)
        self.items.append(item)
        return item

    def _close(self, item, status, reviewer, reason):
        if item.status != "pending":
            raise ValueError("item is already closed")
        if not reviewer.strip() or not reason.strip():
            raise ValueError("a reviewer name and a written reason are required")
        item.status, item.reviewer, item.review_reason = status, reviewer, reason

    def approve(self, item, reviewer, reason):
        self._close(item, "approved", reviewer, reason)

    def reject(self, item, reviewer, reason):
        self._close(item, "rejected", reviewer, reason)