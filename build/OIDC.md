# Single sign-on for the Strelka web interface

Use Docker Compose 2.24.4+ and an OIDC provider that restricts access to
authorized analysts and supplies verified email. Register a confidential
authorization-code client with PKCE and one exact redirect URI
`https://<STRELKA_HOST>/oauth2/callback`. The UI and proxy share the web container's
network namespace. Only the proxy can connect to the UI on loopback.
The adapter maps the provider subject to a Strelka user on first access and
disables password login and API key issuance. All admitted users share scan
history. Use a new database for this issuer and keep its subject mapping stable.
This does not add per-user roles or enable remote gRPC clients.

From the repository root, export STRELKA_HOST (public DNS name),
STRELKA_BIND (private IPv4), STRELKA_ISSUER (HTTPS issuer), STRELKA_CLIENT_ID,
STRELKA_CLIENT_SECRET, STRELKA_COOKIE_SECRET (32 random bytes encoded as
URL-safe base64), STRELKA_DB_PASSWORD (persistent random password), and
STRELKA_TLS_DIR (absolute directory containing certificate.pem and private.key
readable by UID 65532). Forward public TCP 443 to private TCP 8443.

```sh
docker compose -f build/docker-compose-no-build.yaml -f build/docker-compose-oidc.yaml up -d
```

Always supply both files. Running the upstream file alone publishes unauthenticated
ports. The overlay isolates the scanning network, so external enrichment services
are unavailable. Use the UI logout action to clear both local session cookies.
Reload the site to sign in again. The provider session may still be active. Preserve the database volume and password across updates.
