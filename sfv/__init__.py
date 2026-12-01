"""sfv: the reusable short-form-video (SFV) editing core for the BlackHealthMaxxing reels.

Distilled from videos 1-4 (see .claude/skills/sfv-edit/SKILL.md for the playbook). Each video keeps only its own
decisions (cuts, splices, caption breaks, zoom lines, overlays) in a small `Project`; everything that was copied
from video to video lives here, so fixes land once.

    from sfv import Project
    P = Project.load('videos/video5/project.json')
    cs = P.captions()            # 2-3 word caption groups, starts snapped to measured voice onsets
"""
from .project import Project            # noqa: F401
