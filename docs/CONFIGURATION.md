# Configuration reference



Everything ARTEX reads at startup, and the deployment shapes it supports.



- **Precedence**: environment variables and `config.json` are read at startup; where a setting is
  also exposed in the UI, the stored setting wins at runtime. Database connection is startup-only —
  there is no runtime database switcher.
- The UI binds to `127.0.0.1` by default. See [Exposure](#exposure) before changing that.



## Environment variable index

