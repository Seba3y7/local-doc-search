# SQL notes

## SELECT

The SELECT statement reads rows from a table. WHERE filters rows before they are
returned, and ORDER BY sorts the result. LIMIT keeps only the first rows.

## Joins

An INNER JOIN keeps only rows that match in both tables. A LEFT JOIN keeps every
row from the left table and fills the missing right side with NULL.

## Indexes

An index on a column makes lookups faster, but every index also slows down
INSERT and UPDATE because the index has to be updated too. Add indexes to the
columns you filter or join on most often.
