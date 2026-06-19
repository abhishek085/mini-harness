def average(numbers):
    """
    Calculate the arithmetic mean of a list of numbers.
    
    Args:
    numbers (list): A list of numbers for which the mean is to be calculated.
    
    Returns:
    float: The arithmetic mean of the numbers.
    """
    # Check if the input is empty, return 0.0 as the mean
    if not numbers:
        return 0.0
    
    # Calculate the sum of all numbers in the list
    total = sum(numbers)
    
    # Calculate the count of numbers in the list
    count = len(numbers)
    
    # Calculate the arithmetic mean
    average = total / count
    
    # Return the calculated mean, rounding to 2 decimal places
    return round(average, 2)

# ---- harness test suite (model never sees or edits this) ----
def check(call, got, want):
    assert got == want, f"{call} -> {got!r}, expected {want!r}"

check("average([2, 4, 6, 8])", average([2, 4, 6, 8]), 5.0)   # whole-number mean
check("average([1, 2, 2])",    average([1, 2, 2]),    1.67)  # spec: round to 2 dp
check("average([])",           average([]),           0)     # edge: empty list
print("All tests passed!")
