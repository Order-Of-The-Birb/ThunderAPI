from argparse import ArgumentParser
from contextlib import closing
from getpass import getpass
from json import dumps
from pathlib import Path
from sqlite3 import Error, Row, connect

from db_schema import DbSchema


def main() -> None:
	parser = ArgumentParser(description = "Export or erase a login record from a ThunderAPI database.")
	parser.add_argument("action", choices = ("export", "delete"))
	parser.add_argument("--db", required = True, type = Path, help = "Path to the existing users.db")
	args = parser.parse_args()

	try:
		email = getpass("Account email as stored in ThunderAPI: ").strip()
	except (EOFError, KeyboardInterrupt):
		parser.exit(1, "No account email entered.\n")
	if not email:
		parser.error("An account email is required.")

	t = DbSchema.tokens
	mode = "ro" if args.action == "export" else "rw"
	try:
		database = f"{args.db.resolve(strict = True).as_uri()}?mode={mode}"
		with closing(connect(database, uri = True)) as connection:
			if args.action == "export":
				connection.row_factory = Row
				rows = connection.execute(
					f"""
					SELECT {t.EMAIL}, {t.UID}, {t.REQUESTS_CNT}, {t.LAST_USED}, {t.CREATED}, {t.EXPIRES}
					FROM {t.t()}
					WHERE {t.EMAIL} = ?
					""",
					(email,)
				).fetchall()
				result = {"count": len(rows), "entries": [dict(row) for row in rows]}
			else:
				with connection:
					connection.execute("PRAGMA secure_delete = ON")
					deleted = connection.execute(f"DELETE FROM {t.t()} WHERE {t.EMAIL} = ?", (email,)).rowcount
				if deleted:
					try:
						connection.execute("VACUUM")
					except Error as error:
						parser.exit(1, f"Deleted {deleted} record(s), but VACUUM failed: {error}\n")
				result = {"deleted": deleted}
	except (Error, OSError) as error:
		parser.exit(1, f"Database operation failed: {error}\n")

	print(dumps(result, indent = 2))


if __name__ == "__main__":
	main()
