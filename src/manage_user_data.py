from argparse import ArgumentParser
from contextlib import closing
from getpass import getpass
from json import dumps
from pathlib import Path
from sqlite3 import Error, Row, connect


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

	mode = "ro" if args.action == "export" else "rw"
	try:
		database = f"{args.db.resolve(strict = True).as_uri()}?mode={mode}"
		with closing(connect(database, uri = True)) as connection:
			if args.action == "export":
				connection.row_factory = Row
				rows = connection.execute(
					"""
					SELECT email, uidHint, requests_count, last_used, created_at, jwt_expires
					FROM tokens
					WHERE email = ?
					""",
					(email,)
				).fetchall()
				result = {"count": len(rows), "entries": [dict(row) for row in rows]}
			else:
				with connection:
					connection.execute("PRAGMA secure_delete = ON")
					deleted = connection.execute("DELETE FROM tokens WHERE email = ?", (email,)).rowcount
				result = {"deleted": deleted}
	except (Error, OSError) as error:
		parser.exit(1, f"Database operation failed: {error}\n")

	print(dumps(result, indent = 2))


if __name__ == "__main__":
	main()
