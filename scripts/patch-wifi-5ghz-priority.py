#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('drivers/Ath12kWifi')

p = root / 'src/nw_cfg80211_control.c'
s = p.read_text(encoding='utf-8')
old = """  for (unsigned band = 0; band < NUM_NL80211_BANDS; band++) {
    struct ieee80211_supported_band *supported = wiphy->bands[band];
    if (!supported) continue;
    request->req.rates[band] = (1U << supported->n_bitrates) - 1;
    if (freq_bytes || band == NL80211_BAND_6GHZ) continue;
    for (unsigned i = 0; i < supported->n_channels; i++)
      if (!(supported->channels[i].flags & (IEEE80211_CHAN_DISABLED | IEEE80211_CHAN_NO_20MHZ)))
        request->req.channels[request->req.n_channels++] = &supported->channels[i];
  }"""

new = """  for (unsigned pass = 0; pass < 2; pass++) {
    for (unsigned band = 0; band < NUM_NL80211_BANDS; band++) {
      struct ieee80211_supported_band *supported = wiphy->bands[band];
      if (!supported) continue;
      if (pass == 0) request->req.rates[band] = (1U << supported->n_bitrates) - 1;
      if (freq_bytes || band == NL80211_BAND_6GHZ) continue;
      for (unsigned i = 0; i < supported->n_channels; i++) {
        u32 flags = supported->channels[i].flags;
        if (flags & (IEEE80211_CHAN_DISABLED | IEEE80211_CHAN_NO_20MHZ)) continue;
        bool is_passive = (flags & (IEEE80211_CHAN_RADAR | IEEE80211_CHAN_NO_IR)) != 0;
        if (is_passive == (pass == 1))
          request->req.channels[request->req.n_channels++] = &supported->channels[i];
      }
    }
  }"""

if new not in s:
    assert old in s, 'expected scan loop not found in nw_cfg80211_control.c'
    p.write_text(s.replace(old, new, 1), encoding='utf-8')

d = root / 'userspace/driver_sheng.c'
ds = d.read_text(encoding='utf-8')
old_to = 'eloop_register_timeout(15, 0, sheng_scan_timeout, driver, NULL);'
new_to = 'eloop_register_timeout(20, 0, sheng_scan_timeout, driver, NULL);'
if old_to in ds:
    d.write_text(ds.replace(old_to, new_to, 1), encoding='utf-8')

print('Patched Ath12kWifi: non-DFS 5GHz priority + 20s scan timeout')
