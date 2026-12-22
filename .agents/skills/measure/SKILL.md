---
name: measure
description: Use before you measure, compare or speed up code, or claim that it is fast, small or unused.
---

# Measure

- Before you build, multiply: how many times, how many bytes, on disk, network, memory and CPU. The large gains are in the design.
- Choose the one number that a person feels, such as the time from a key to the answer. Measure it on real input at its real size, and at ten times that size.
- Use the release build. Run the two versions in turn, and give the median, the spread and the count. A difference inside the spread is none.
- Show that the measure can fail: a version known to be slower must read slower.
- Profile, change one cause, measure again. Take the change out when the number stays.
- For memory, take the peak of the process and its growth over many repeats.
- Guard a number with a count in a test, such as allocations, bytes or queries. Seconds change with the load of the machine.
- An empty search does not prove that code is unused. Start from each entry point and from records of real use, and say what neither covers.
