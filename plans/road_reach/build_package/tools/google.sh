# google.sh: puts GOOGLE_MAPS_API_KEY of the main folder's .env into the environment, and nothing else of that file.
# Source it after settings.sh, only in api.sh and google_py.sh, never for the tests. It never prints the key
key=$(sed -n "s/^[[:space:]]*GOOGLE_MAPS_API_KEY[[:space:]]*=[[:space:]]*//p" "$MAIN_FOLDER/.env" | head -1 | tr -d "\r'\"")
if [ -n "$key" ]; then
  export GOOGLE_MAPS_API_KEY="$key"
else
  echo "no GOOGLE_MAPS_API_KEY in the main folder's .env: routes will be straight lines"
fi
unset key
