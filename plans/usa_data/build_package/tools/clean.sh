# clean.sh: S6. Run it in the Bash tool, with the commit before the phase: bash tmp/tools/clean.sh <commit>
# It lists what changed, and finds email addresses and phone numbers in what the phase added
base=${1:?the commit before the phase}
git status --porcelain
added=$( { git diff --name-only --diff-filter=A "$base"; git ls-files --others --exclude-standard; } | sort -u)
found=0
for file in $added; do
  [ -f "$file" ] || continue
  hits=$(grep -nIE '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}|\(?[0-9]{3}\)?[ .-][0-9]{3}-[0-9]{4}' "$file" | head -3)
  if [ -n "$hits" ]; then
    echo "$hits" | sed "s#^#$file: #"
    found=1
  fi
done
[ $found -eq 0 ] && echo "no email address and no phone number in what the phase added"
exit $found
