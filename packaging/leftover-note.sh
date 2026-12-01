# Inkline installed for one person with the .run installer (in ~/.local) comes before an Inkline installed for
# everyone: that person's menu shows its entry and its icon, so they keep seeing an old version's. The deb, rpm and
# Arch packages say so after installing, with the command that removes it (their settings and designs stay).
# The same text is in packaging/arch/inkline.install and packaging/rpm/inkline.spec (tests/test_stores.py checks).
inkline_leftover_note() {
  for home in ${INKLINE_HOMES:-/home/* /root}; do   # (INKLINE_HOMES: the tests' own)
    found=""
    for f in "$home/.local/share/applications/inkline.desktop" "$home/.local/share/icons/hicolor/scalable/apps/inkline.svg" \
             "$home"/.local/share/icons/hicolor/*/apps/inkline.png; do
      [ -e "$f" ] && found=1
    done
    [ -n "$found" ] || continue
    echo "Note: an Inkline installed for one person is still in $home/.local. Its menu entry and icon come before"
    echo "this one's there, so that person sees the old ones. To remove it (settings and designs stay), they run:"
    if [ -f "$home/.local/share/inkline/uninstall.sh" ]; then
      echo "  sh $home/.local/share/inkline/uninstall.sh"
    else
      echo "  rm -f ~/.local/share/applications/inkline.desktop ~/.local/share/icons/hicolor/*/apps/inkline.*"
    fi
  done
  return 0
}
