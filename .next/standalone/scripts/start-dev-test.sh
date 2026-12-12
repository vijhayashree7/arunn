#!/bin/bash
# Dev server with TEST-ONLY OAuth overrides (mock Google IdP on :4761).
# Production runs WITHOUT these env vars — real Google endpoints apply.
cd /home/z/my-project
export GOOGLE_CLIENT_ID="test-client-id"
export GOOGLE_CLIENT_SECRET="test-client-secret"
export GOOGLE_REDIRECT_URI="http://localhost:3000/api/auth/google/callback"
export OAUTH_TEST_AUTH_ENDPOINT="http://localhost:4761/auth"
export OAUTH_TEST_TOKEN_ENDPOINT="http://localhost:4761/token"
export OAUTH_TEST_USERINFO_ENDPOINT="http://localhost:4761/userinfo"
exec node node_modules/.bin/next dev -p 3000
