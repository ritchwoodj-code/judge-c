# Scene 06: The sandbox and the tools

I give the agent a small document-control app inside a Docker container.
The agent reaches that app through five tools, and the null harness adds nothing else.
The tools are read_file, write_file, sql_query, api_get and api_post.

The app keeps its records in tables that a real project office would recognize.
It holds sheets, rooms, room renumbering, equipment, doors, hardware sets and fire alarm devices.
It also holds spec requirements, submittals, RFIs, addenda, change orders and closeout documents.

I split the data so the agent can't skip the hard path.
The sql_query tool opens a read-only connection that reaches the export tables only.
The agent reads the live records only through api_get, one page at a time.
I set the page size as a knob, so a long task needs many calls.

I also inject faults from a seeded schedule, the way a real server misbehaves.
The API sometimes returns a 429 with a Retry-After header, and sometimes a 500.
Each fault-tier task also serves one stale read that the agent must catch.

The container's network policy denies every connection out of the sandbox.
The agent can't look anything up online, so it must work from the project records alone.
