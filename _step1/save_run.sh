# usage: save_run.sh <project> <before|after>
P=projects/$1; D=_step1/$2/run; mkdir -p $D/renders
for f in brief.json plan.md strategy.md hooks.md scripts.md shotlist.json prompts.json shots.md review.json review.md report.md clickup.md STATUS.md; do cp $P/$f $D/; done
cp $P/renders/index.json $D/renders/
for a in $P/renders/*/; do n=$(basename $a); mkdir -p $D/renders/$n; cp $a/qa.md $a/captions.srt $a/project.json $a/scene-*.html $D/renders/$n/; done
