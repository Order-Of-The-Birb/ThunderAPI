# ThunderAPI privacy policy

ThunderAPI is an unofficial service that passes requests to Gaijin on your behalf.
The operator of **thunderapi.mahoyoshino.hu** is the controller for the official instance. Use the operator's contact email in its [API documentation](https://thunderapi.mahoyoshino.hu/docs) for privacy requests. If no address is listed, ask the project contact, [Maho Yoshino](mailto:mahoyoshino@proton.me), how to reach the operator before sending account details.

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

ThunderAPI also receives player data from Gaijin when callers request player profiles, squadron details, or replays. The API can return account identifiers, display names, memberships and match results about players who have never used ThunderAPI. When Gaijin supplies a squadron applicant's IP address, ThunderAPI uses a local database to look up the approximate city, country and UTC offset and can return these to the caller. Replay results may be cached in memory. The account database tool covers login records only.

## Retention and safeguards

Login records are eligible for automatic deletion after 24 hours without authenticated activity. The application checks at startup and on its scheduled refresh cycle every 10 minutes while running. Records can be removed earlier when the Gaijin session expires. A signed-in user can remove their current login record with `DELETE /v1/remove`.

The official operator stores the login database on its own hardware and keeps no database backups. The operator reports that production logs exclude login email addresses and are kept short term. HTTP access logs can contain client IP addresses, timestamps, request paths, query strings and response codes. ThunderAPI also uses client IP addresses for rate limiting. The bundled file logger is configured for daily rotation with up to five old files.

## Lawful bases and international transfers

The official operator relies on legitimate interests under GDPR Article 6(1)(f) to authenticate accounts, rate-limit requests and prevent abuse. The operator still needs to specify the basis for returning other players' data, including squadron applicant locations. [GDPR Articles 6, 13 and 14](https://eur-lex.europa.eu/eli/reg/2016/679/)

The official operator keeps its database on its own infrastructure. The public documentation at the official hostname is served through Cloudflare, and ThunderAPI sends sign-in and game requests to Gaijin as described above. The operator still needs to confirm which requests pass through the proxy, how long it keeps logs and which international transfers and safeguards apply. [Official API](https://thunderapi.mahoyoshino.hu/docs) · [Gaijin privacy policy](https://legal.gaijin.net/en/privacypolicy)

## Your rights

Where the GDPR applies, you can request access or correction and, where the relevant conditions are met, erasure, restriction of processing, or a portable copy. You may object where the applicable basis gives you that right, and you may withdraw consent where processing relies on consent.
Contact the instance operator through its privacy contact. Describe your request. For a login record, include the account email. For player information, identify the player and the API result in question. Keep passwords, verification codes, and tokens out of the request.
The operator may ask for proportionate proof of account control where necessary. Under Article 12, it generally responds within one month and informs you within that month if a permitted extension applies.
You can also lodge a complaint with a competent data protection authority. [GDPR Articles 12–21 and 77](https://eur-lex.europa.eu/eli/reg/2016/679/) · [European data protection authorities](https://www.edpb.europa.eu/about-edpb/our-members_en)

## Operator procedure

1. Verify the request and account control before disclosing, changing, or erasing data. If identity is in reasonable doubt, request only the information needed to confirm it. Record the request, decision, and any applicable restriction in a restricted request register.
2. For a database export, use `python src/manage_user_data.py export --db data/users.db` from the project directory. Enter the exact stored email at the prompt. The command writes JSON to standard output with the stored timestamps in Unix seconds. It omits bearer-token hashes, Gaijin tokens, and encryption keys. Store and deliver the export securely.
3. To erase a record, stop every ThunderAPI process using the database and run `python src/manage_user_data.py delete --db data/users.db`. The command reports the number of deleted records, and repeating it after removal returns zero. Keep the service stopped until deletion commits so an in-flight login cannot restore the row. Restart when the operation is complete.
4. For wider access, erasure, or restriction requests, review relevant logs, provider data, caches, and backups separately. Document any applicable retention exception and prevent erasures from being reversed on restore. For correction or objection, assess the request and explain what action was taken. Take care to preserve information relating to other people.

Both commands target a pre-existing SQLite file and work with the standard library. On a Docker deployment, the same checkout can run the commands on the host against the mounted `data/users.db`, or use a one-off service container and the path `/data/users.db`.
For your own deployment, set `CONTACT_NAME` and `CONTACT_EMAIL` in `.env` to publish the controller's name and privacy contact in the API documentation. Set `PRIVACY_POLICY_URL` to your deployment's notice. Document your purposes, lawful bases, providers, transfers, and log and backup retention. Restrict access to logs, exports, backups and encryption keys.
