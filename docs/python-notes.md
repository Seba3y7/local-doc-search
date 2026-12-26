# Python notes

## Lists and tuples

A list is mutable, so you can append to it and change items in place. A tuple
cannot be changed after it is created, which makes it useful for fixed groups
of values like a coordinate pair.

List slicing copies part of the list: `items[1:4]` returns a new list with the
items at positions 1, 2 and 3.

## Dictionaries

A dictionary stores key and value pairs and looks a key up in constant time on
average. Use `dict.get(key, default)` when a missing key should not raise a
KeyError.

## Virtual environments

A virtual environment keeps the packages for one project separate from the rest
of the machine. Create one with `python -m venv .venv` and activate it before
installing anything.
