
from sqlalchemy.dialects import postgresql
from app.core.database import Base
from app import models

dialect = postgresql.dialect()

for table_name, table in Base.metadata.tables.items():
    print("\n" + "=" * 75)
    print(f"TABLE: {table_name}")
    print("=" * 75)

    print("\nCOLUMNS:")
    for column in table.columns:
        print(
            f"  {column.name}: "
            f"{column.type.compile(dialect=dialect)}, "
            f"nullable={column.nullable}, "
            f"primary_key={column.primary_key}, "
            f"unique={column.unique}, "
            f"server_default={column.server_default}"
        )

    print("\nFOREIGN KEYS:")
    for fk in table.foreign_keys:
        print(f"  {fk.parent.name} -> {fk.target_fullname}")

    print("\nCONSTRAINTS:")
    for constraint in table.constraints:
        print(f"  {constraint}")

    print("\nINDEXES:")
    for index in table.indexes:
        columns = ", ".join(column.name for column in index.columns)
        print(f"  {index.name}: ({columns}), unique={index.unique}")

print("\n" + "=" * 75)
print(f"TOTAL TABLES: {len(Base.metadata.tables)}")
print("=" * 75)
