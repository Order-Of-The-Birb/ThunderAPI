# ThunderAPI privacy policy

ThunderAPI is an unofficial service that passes requests to Gaijin on your behalf.
The project lists **thunderapi.mahoyoshino.hu** as its hosted instance and [Maho Yoshino](mailto:mahoyoshino@proton.me) as the project contact.
Use that contact for questions about the hosted instance. The hosted instance's legal controller and designated privacy contact are pending operator confirmation.
For a separately hosted instance, contact its operator and consult its own policy.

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

ThunderAPI also receives player data from Gaijin when callers request player profiles, squadron details, or replays. This can include account identifiers, display names, memberships, and match results, including for players who did not log in to ThunderAPI. Replay results may be cached in memory. The account database tool covers login records only.

## Retention and safeguards

Login records are eligible for automatic deletion after 24 hours without authenticated activity. The application checks at startup and on its scheduled refresh cycle every 10 minutes while running. Records can be removed earlier when the Gaijin session expires. A signed-in user can remove their current login record with `DELETE /v1/remove`.

The application uses client IPs to apply rate limits. Its HTTP access logs can retain IPs, timestamps, request paths and query strings, and response status codes. The bundled logging configuration keeps the current log and up to five daily rotations. Hosting, container, proxy, and backup systems can apply their own retention schedules. Stored copies or SQLite recovery data may persist after an account row is deleted.

## Lawful bases and international transfers

The controller must publish a lawful basis for each purpose. Processing necessary to provide a service under an applicable contract can fall under GDPR Article 6(1)(b). Limited security, abuse prevention, and operational logging may rely on Article 6(1)(f) when the controller documents the legitimate interest and the balancing assessment. The controller must separately assess the basis and transparency requirements for player information received from Gaijin, as well as any processing required by law. [GDPR Articles 5, 6, 13, and 14](https://eur-lex.europa.eu/eli/reg/2016/679/)

Gaijin and the instance's infrastructure providers may process data across borders. The controller must identify the recipients and destinations that apply to its deployment and disclose any applicable safeguards, such as an adequacy decision or contractual safeguards, and how to obtain a copy. [GDPR Articles 13, 14, and 44–49](https://eur-lex.europa.eu/eli/reg/2016/679/)

## Your rights

Where the GDPR applies, you can request access or correction and, where the relevant conditions are met, erasure, restriction of processing, or a portable copy. You may object where the applicable basis gives you that right, and you may withdraw consent where processing relies on consent.
Contact the instance operator through its privacy contact. Provide the account email and describe your request. Keep passwords, verification codes, and tokens out of the request.
The operator may ask for proportionate proof of account control where necessary. Under Article 12, it generally responds within one month and informs you within that month if a permitted extension applies.
You can also lodge a complaint with a competent data protection authority. [GDPR Articles 12–21 and 77](https://eur-lex.europa.eu/eli/reg/2016/679/) · [European data protection authorities](https://www.edpb.europa.eu/about-edpb/our-members_en)

## Operator procedure

1. Verify the request and account control before disclosing, changing, or erasing data. If identity is in reasonable doubt, request only the information needed to confirm it. Record the request, decision, and any applicable restriction in a restricted request register.
2. For a database export, use `python src/manage_user_data.py export --db data/users.db` from the project directory. Enter the exact stored email at the prompt. The command writes JSON to standard output with the stored timestamps in Unix seconds. It omits bearer-token hashes, Gaijin tokens, and encryption keys. Store and deliver the export securely.
3. To erase a record, stop every ThunderAPI process using the database and run `python src/manage_user_data.py delete --db data/users.db`. The command reports the number of deleted records, and repeating it after removal returns zero. Keep the service stopped until deletion commits so an in-flight login cannot restore the row. Restart when the operation is complete.
4. For wider access, erasure, or restriction requests, review relevant logs, provider data, caches, and backups separately. Document any applicable retention exception and prevent erasures from being reversed on restore. For correction or objection, assess the request and explain what action was taken. Take care to preserve information relating to other people.

Both commands target a pre-existing SQLite file and work with the standard library. On a Docker deployment, the same checkout can run the commands on the host against the mounted `data/users.db`, or use a one-off service container and the path `/data/users.db`.
Before deployment, publish the controller's legal identity and privacy contact, confirmed lawful bases, providers, transfers, and actual log and backup retention. Review reverse-proxy and container logging, restrict access to logs, exports, backups, and encryption keys, and avoid recording credentials or request bodies. Set `PRIVACY_POLICY_URL` so the API links to the notice for your deployment.
