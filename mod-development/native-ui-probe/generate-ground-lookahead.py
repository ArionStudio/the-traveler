#!/usr/bin/env python3
"""Reuse reviewed endpoint identity and search; ownership and two-query budget only."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT/'candidates/ground-lookahead-v1/planner_ground_lookahead_search.ws'
def generate(endpoint,step):
    a=endpoint.index('@addMethod(CR4Game)\nfunction TravelerGroundSuccessorEndpointRead(')
    b=endpoint.index('@addMethod(CR4Game)',a+20)
    original=endpoint[a:b]
    changed=original.replace('TravelerGroundSuccessorEndpoint','TravelerGroundLookaheadEndpoint').replace('TravelerGroundSuccessorNativeCurrent','TravelerGroundLookaheadNativeCurrent').replace('TravelerGroundSuccessorIntent','TravelerGroundLookaheadIntent').replace('TravelerGroundSelectedFirst(candidate)','TravelerGroundLookaheadPairCurrent(candidate)')
    reverse=changed.replace('TravelerGroundLookaheadEndpoint','TravelerGroundSuccessorEndpoint').replace('TravelerGroundLookaheadNativeCurrent','TravelerGroundSuccessorNativeCurrent').replace('TravelerGroundLookaheadIntent','TravelerGroundSuccessorIntent').replace('TravelerGroundLookaheadPairCurrent(candidate)','TravelerGroundSelectedFirst(candidate)')
    assert reverse==original
    search=step.replace('traveler_ground_background_step','traveler_ground_lookahead_step').replace('TravelerGroundRecomputeIntent','TravelerGroundLookaheadIntent').replace('queries < 4','queries < 2')
    assert search.replace('traveler_ground_lookahead_step','traveler_ground_background_step').replace('TravelerGroundLookaheadIntent','TravelerGroundRecomputeIntent').replace('queries < 2','queries < 4')==step
    return '// Generated ownership/pair-validation/two-query substitutions only.\n'+search+'\n'+changed
if __name__=='__main__':OUTPUT.write_text(generate((ROOT/'candidates/ground-successor-v1/planner_ground_successor.ws').read_text(),(ROOT/'source/planner_ground_background_step.ws').read_text()))
