#!/bin/sh
# usage: run.sh <source dir> <suffix for the output files>
# Runs the reproduction, the control and the variant search against the files in <source dir>
# (bip-waystone.md and bip-0341.mediawiki of BitcoinWaystone/bips e656aaba, p2mr.py of
# bitcoin-hashstone/bips 621d3bb8) and the node test framework of bitcoin-dev d8b78453.
D=/work/repro/evidence
SRC=$1; S=$2
python3 $D/lead.py $SRC $D/lead$S.txt; echo "lead exit=$?"
python3 $D/refute.py $SRC $D/refute$S.txt; echo "refute exit=$?"
python3 $D/variants.py $SRC /work/pin/test/functional $D/variants$S.txt; echo "variants exit=$?"
