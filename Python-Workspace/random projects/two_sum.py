from typing import List
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        seen = {}
        
        # Loop over each index and value in nums
        for i, num in enumerate(nums):
            complement = target - num
            
            # If the complement is already in seen, we found the pair
            if complement in seen:
                return [seen[complement], i]
            
            # Store the current number and its index
            seen[num] = i