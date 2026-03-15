#!/usr/bin/env python3
"""冒泡排序实现"""


def bubble_sort(arr: list) -> list:
    """冒泡排序（原地排序）"""
    n = len(arr)
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True
        if not swapped:  # 优化：已排序则提前退出
            break
    return arr


def test_bubble_sort():
    """单元测试"""
    assert bubble_sort([5, 2, 8, 1, 9]) == [1, 2, 5, 8, 9]
    assert bubble_sort([3, 3, 3]) == [3, 3, 3]
    assert bubble_sort([]) == []
    assert bubble_sort([1]) == [1]
    print("✅ 所有测试通过")


if __name__ == "__main__":
    test_bubble_sort()
    print(bubble_sort([64, 34, 25, 12, 22, 11, 90]))