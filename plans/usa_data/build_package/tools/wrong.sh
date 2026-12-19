# wrong.sh: proves that settings.sh stops at the owner's database. It has to print WRONG DATABASE OR FOLDER
T=$(dirname "$0")
sed 's#^export DB_PORT=.*#export DB_PORT=27017#' "$T/w.sh" > "$T/w-wrong.sh"
sed 's#/w\.sh"#/w-wrong.sh"#' "$T/settings.sh" > "$T/settings-wrong.sh"
bash "$T/settings-wrong.sh"; echo "exit $?"
rm "$T/w-wrong.sh" "$T/settings-wrong.sh"
