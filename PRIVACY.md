# ThunderAPI privacy policy

ThunderAPI is an unofficial service that passes requests to Gaijin on your behalf.
The operator of **thunderapi.mahoyoshino.hu** is the data controller for the official instance. For privacy requests, contact **Maho Yoshino** at [thunderapi-support@mahoyoshino.hu](mailto:thunderapi-support@mahoyoshino.hu), as listed in the [official API documentation](https://thunderapi.mahoyoshino.hu/docs).

Independent instances have their own controllers, privacy contacts and hosting arrangements. Check the privacy policy linked from the API documentation on the instance you use.

## Login records and account requests

| Data | Purpose |
| --- | --- |
| Gaijin account email | Identifies the login record so a new login can replace the previous one and the operator can locate the record for a verified account request. |
| Hash of the ThunderAPI bearer token | Validates requests made with the token issued by ThunderAPI. |
| Gaijin session token, expiry, refresh token, and account ID | Authenticate and renew requests to Gaijin for the account. The two Gaijin tokens are encrypted in the database with the instance's Fernet key. |
| Request count and last activity | Track usage, investigate abuse, and identify inactive login records. |
| Creation time | Gives the operator and account holder the date the current record was first stored. Replacing a login preserves the record's original creation time. |

ThunderAPI sends the email, password, an instance identifier, and any required verification code or challenge ID to Gaijin for sign-in.
User passwords and verification codes are handled in memory during sign-in and may be held while a two-factor challenge is pending.
Token refresh sends the Gaijin refresh token. Authenticated requests send the relevant Gaijin session token, the account ID where required, and the inputs needed for the requested operation. [Gaijin privacy policy](https://legal.gaijin.net/en/privacypolicy)

## Player and squadron data

ThunderAPI receives player data from Gaijin when callers request player profiles, squadron details or replays. The API can return account identifiers, display names, memberships and match results about players who have never used ThunderAPI. Replay results may be cached in memory. The account database tool covers login records only.

When Gaijin supplies a squadron applicant's IP address, ThunderAPI uses a local database to estimate the applicant's current UTC offset. A VPN can cause the estimate to reflect the VPN server's time zone. The `offset` field gives the UTC offset rounded down to whole hours (for example, UTC-03:30 becomes `-4`). It is `null` if the lookup fails. Applicant responses omit the IP address, city and country.

Both the squadron details and the applicant list can include this estimate. If Gaijin makes applicant information available to an instance's server account, anyone can retrieve that information, including the estimated offset, through either route without signing in to ThunderAPI.

## Retention and safeguards

Login records are eligible for automatic deletion after 24 hours without authenticated activity. The application checks at startup and on its scheduled refresh cycle every 10 minutes while running. Records can be removed earlier when the Gaijin session expires. A signed-in user can remove their current login record with `DELETE /v1/remove`.

The official operator hosts the login database on its own hardware and keeps no database backups. ThunderAPI uses client IP addresses for rate limiting. HTTP access logs can contain client IP addresses, timestamps, request paths, query strings and response codes.

- **Application logs.** The operator reports that local production logs exclude login email addresses. The bundled file logger rotates daily and is configured to keep up to five old files.
- **Cloudflare traffic analytics.** Cloudflare retains aggregate traffic statistics and displays them in the operator's dashboard. The operator has not enabled raw access log exports. Cloudflare describes its logging and retention in its [privacy policy](https://www.cloudflare.com/privacypolicy/).

## Lawful bases and international transfers

The official operator relies on legitimate interests under [GDPR Article 6(1)(f)](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) to authenticate accounts, rate-limit requests and prevent abuse.

The official operator also relies on legitimate interests under Article 6(1)(f) to return requested player profiles, squadron memberships and replay results. These help callers identify players, check squadron rosters and review matches. The same basis applies to deriving and sharing applicants' UTC offsets from the IP addresses Gaijin supplies. Squadron tools can use these offsets to plan battles and other group activities across time zones.

The operator weighed these interests against players' privacy and reasonable expectations. Applicants can expect squadron administrators to see their applications, but the server account can make applicant information available to a wider audience. ThunderAPI rate-limits requests and limits location information to the current UTC offset, which is enough to compare local times.

All requests to the official instance, including sign-in and API traffic, pass through [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/). Cloudflare terminates TLS at its edge and forwards requests to the operator's server. As a processor, Cloudflare may process request data outside the European Economic Area. Its [Data Processing Addendum](https://www.cloudflare.com/cloudflare-customer-dpa/) provides for EU Standard Contractual Clauses where applicable to restricted transfers. ThunderAPI also sends sign-in and game requests to Gaijin as described above.

## Your rights

Where the GDPR applies, you can request access or correction and, where the relevant conditions are met, erasure, restriction of processing, or a portable copy. You may object where the applicable basis gives you that right, and you may withdraw consent where processing relies on consent.
Contact the instance operator through its privacy contact. Describe your request. For a login record, include the account email. For player information, identify the player and the API result in question. Keep passwords, verification codes, and tokens out of the request.
The operator may ask for proportionate proof of account control where necessary. Under Article 12, it generally responds within one month and informs you within that month if a permitted extension applies.
You can also lodge a complaint with a competent data protection authority. [GDPR Articles 12–21 and 77](https://eur-lex.europa.eu/eli/reg/2016/679/) · [European data protection authorities](https://www.edpb.europa.eu/about-edpb/our-members_en)

## Operator procedure

Run the commands from the project directory with Python's standard library. Replace `DB_PATH` with the existing SQLite database used by the instance handling the request. Verify the live deployment's configuration and mounts first, especially if you also have a development database.

| Where you run the command | Default `DB_PATH` |
| --- | --- |
| Host using the supplied Compose file | `./data/users.db` in the deployed project |
| One-off Compose container with the same volume | `/data/users.db` |
| Direct Python deployment with debug mode off | `/data/users.db` |
| Direct Python deployment with `DEBUG_MODE=1` | `./data/users.db` in the project |

1. Verify the request and account control before disclosing, changing, or erasing data. If identity is in reasonable doubt, request only the information needed to confirm it. Record the request, decision, and any applicable restriction in a restricted request register.
2. To export a record, run `python src/manage_user_data.py export --db DB_PATH` and enter the exact stored email at the prompt. The JSON output contains `count` and `entries`. A count of zero means no record matched. Timestamps use Unix seconds. The request count and last activity reflect the last database write and may omit recent requests. The export excludes bearer-token hashes, Gaijin tokens and encryption keys. Store and deliver it securely.
3. To erase a record, stop every ThunderAPI process using the database and run `python src/manage_user_data.py delete --db DB_PATH`. Enter the verified email at the prompt. Keep the service stopped until the command finishes so an in-flight login cannot restore the row. The command reports the number of deleted records. It uses SQLite's `secure_delete` setting and runs `VACUUM` after committing a deletion. Allow up to twice the database size in free disk space. If `VACUUM` fails, the deletion has already committed. Fix the reported problem and run `VACUUM` separately. Repeating the deletion returns zero and skips compaction. These steps cannot guarantee removal of residual data in storage snapshots or other copies.
4. For wider access, erasure, or restriction requests, review relevant logs, provider data, caches, and backups separately. Document any applicable retention exception and prevent erasures from being reversed on restore. For correction or objection, assess the request and explain what action was taken. Take care to preserve information relating to other people.

For your own deployment, set `CONTACT_NAME` and `CONTACT_EMAIL` to publish the controller's name and privacy contact in the API documentation. Set `PRIVACY_POLICY_URL` to your deployment's notice. Compose loads these settings from `.env`. For a direct Python launch, set them in the process environment. Document your purposes, lawful bases, providers, transfers, and log and backup retention. Restrict access to logs, exports, backups and encryption keys.
