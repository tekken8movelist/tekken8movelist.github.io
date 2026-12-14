CREATE TABLE IF NOT EXISTS tool_counts (
  day TEXT NOT NULL,
  language TEXT NOT NULL CHECK(language IN ('hans', 'hant', 'en')),
  entry TEXT NOT NULL CHECK(entry IN ('hub', 'fighter', 'finder', 'tools', 'direct')),
  tool TEXT NOT NULL CHECK(tool IN ('switch', 'explorer', 'review', 'finder', 'strings')),
  event TEXT NOT NULL CHECK(event IN (
    'impression', 'click', 'open', 'compare', 'filter', 'reveal',
    'finish', 'customize', 'pad', 'source', 'share', 'heatmap', 'relax'
  )),
  total INTEGER NOT NULL CHECK(total > 0),
  PRIMARY KEY(day, language, entry, tool, event)
) WITHOUT ROWID;
