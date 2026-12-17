# Photorealistic stage render — adapted from corpus's vmdscripts/single.tcl
# (paper-style palette: type 1 yellow, type 2 purple, types 3/4 gray substrate)
# Usage: vmd -dispdev text -e render_stage.tcl -args <dumpfile> <outprefix>

set dumpfile [lindex $argv 0]
set outprefix [lindex $argv 1]

mol new $dumpfile type {lammpstrj} first 0 last -1 step 1 waitfor all
animate goto end

# Three reps: A beads, B beads, substrate
mol delrep 0 0

mol addrep 0
mol modselect 0 0 type 1
mol modstyle  0 0 VDW 0.5 20.0
mol modcolor  0 0 ColorID 4
mol modmaterial 0 0 AOShiny

mol addrep 0
mol modselect 1 0 type 2
mol modstyle  1 0 VDW 0.5 20.0
mol modcolor  1 0 ColorID 11
mol modmaterial 1 0 AOShiny

mol addrep 0
mol modselect 2 0 type 3 4
mol modstyle  2 0 VDW 0.4 20.0
mol modcolor  2 0 ColorID 2
mol modmaterial 2 0 AOShiny

# Paper palette: yellow (4), purple (11), gray (2)
color Display Background white
display projection Perspective
display depthcue   off
display antialias  on
display ambientocclusion on
display shadows    on
axes location off

# View 1: perspective
display resetview
rotate x by -75
rotate z by -10
scale by 1.4
render TachyonInternal "${outprefix}_persp.tga"

# View 2: top-down
display resetview
mol showrep 0 2 0
scale by 1.5
render TachyonInternal "${outprefix}_top.tga"
mol showrep 0 2 1

# View 3: side cross-section
display resetview
rotate x by -90
scale by 1.4
render TachyonInternal "${outprefix}_side.tga"

quit
