# VISION beamline operation — workflow knowledge

This project exposes the NSLS-II 11-BM (CMS) beamline as MCP servers. When a user
gives a natural-language beamline instruction, translate it into executable
Bluesky/SciAnalysis Python by **selecting the right MCP tools and supplying the
parameters**. The tools return the canonical code snippet for each operation;
you compose them into the final program.