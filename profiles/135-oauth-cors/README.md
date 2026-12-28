# 135 — OAuth2/OIDC + CORS

Web-app essentials on the API layer: OAuth2 authorization-code flow (with a mock
provider for local demo), token introspection, and CORS handling on the http worker.

## What it demonstrates

- OAuth2 auth-code flow: /oauth/authorize -> consent -> code -> /oauth/token -> access token
- Bearer-token check middleware on protected routes (61-authentication pattern)
- CORS: preflight OPTIONS + Access-Control-Allow-* headers, configurable origins

## Try it

```sh
./switch 135
iii compose --up

curl -i -X OPTIONS localhost:8080/api/data -H 'Origin: https://app.example.com' -H 'Access-Control-Request-Method: GET'   # preflight
curl localhost:8080/oauth/authorize?client_id=demo&redirect_uri=http://localhost/cb
curl -X POST localhost:8080/oauth/token -d '{"grant_type":"authorization_code","code":"demo-code","client_id":"demo"}'
curl -H "Authorization: Bearer <token>" localhost:8080/api/data
```

## Functions

| Function | Purpose |
|---|---|
| `oauth::authorize` | mock authorize endpoint (issues code) |
| `oauth::token` | exchange code for access token (stored in state) |
| `oauth::verify` | introspect a bearer token |
| `api::data` | protected resource (requires valid token + CORS headers) |
