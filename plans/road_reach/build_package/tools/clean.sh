# clean.sh: S6. Run it in the Bash tool, with the commit before the phase: bash tmp/tools/clean.sh <commit>
# It lists what changed, and finds email addresses, phone numbers and Google keys in every line that the phase added
base=${1:?the commit before the phase}
git status --porcelain
EMAIL='[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}'
PHONE='\(?[0-9]{3}\)?[ .-]?[0-9]{3}[ .-][0-9]{4}'
KEY='AIza[0-9A-Za-z_-]{35}'
found=0
for file in $( { git diff --name-only "$base"; git ls-files --others --exclude-standard; } | sort -u); do
  [ -f "$file" ] || continue
  if git ls-files --error-unmatch "$file" > /dev/null 2>&1; then
    added=$(git diff --unified=0 --no-color "$base" -- "$file" | grep '^+' | grep -v '^+++')
  else
    added=$(cat "$file")
  fi
  hits=$(printf '%s\n' "$added" | grep -IE "$EMAIL|$PHONE" | head -3)
  if [ -n "$hits" ]; then
    printf '%s\n' "$hits" | sed "s#^#$file: #"
    found=1
  fi
  # named, never shown
  if printf '%s\n' "$added" | grep -qE "$KEY"; then
    echo "$file: a Google key"
    found=1
  fi
done
if [ $found -eq 0 ]; then echo "no email address, no phone number and no Google key in what the phase added"; fi
exit $found
