import sqlparse

def test_sql(sql):
    parsed = sqlparse.parse(sql)
    print(f"SQL: {sql}")
    print(f"Parsed statements: {len(parsed)}")
    for i, stmt in enumerate(parsed):
        print(f"  Statement {i+1}: {stmt.get_type()} - {stmt}")

test_sql("SELECT * FROM table;")
test_sql("SELECT * FROM table; DROP TABLE users;")
test_sql("SELECT * FROM table")
