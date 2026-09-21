#!/usr/bin/env bash
# Grab an interactive GPU node for debugging. Edit PROJECT first.
PROJECT="${PROJECT:-CHANGEME}"
[[ "$PROJECT" == "CHANGEME" ]] && { echo "set PROJECT=<your project code> first"; exit 1; }
exec qsub -I -P "$PROJECT" \
  -l select=1:ncpus=8:ngpus=1:mem=48G:centos=skylake \
  -l walltime=04:00:00
