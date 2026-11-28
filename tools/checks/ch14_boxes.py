def _reference_iou(a, b):
    width = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    height = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    intersection = width * height
    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    return intersection / (area_a + area_b - intersection)


def _reference_matches(detections, targets):
    available = set(range(len(targets)))
    for box, confidence in sorted(detections, key=lambda pair: -pair[1]):
        if available:
            best = max(available, key=lambda idx: _reference_iou(box, targets[idx]))
            if _reference_iou(box, targets[best]) >= 0.5:
                available.remove(best)
    hits = len(targets) - len(available)
    return hits, len(detections) - hits, len(available)
