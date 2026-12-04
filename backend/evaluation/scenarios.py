from dataclasses import dataclass
@dataclass(frozen=True)
class Scenario:
    id: str
    timeline: tuple = ((),)
    profile: str = 'standard'
    special: str = ''

def scenarios():
    return [Scenario('normal'),Scenario('classroom_fire',special='room-203'),Scenario('corridor_fire',special='floor-2-corridor'),
      Scenario('stair_a',(('stair-west',),)),Scenario('stair_b',(('stair-east',),)),
      Scenario('exit_a',(('exit-west',),)),Scenario('exit_b',(('exit-east',),)),
      Scenario('new_hazard',((),('stair-west',))),Scenario('sequential',((),('stair-west',),('stair-west','stair-east'))),
      Scenario('both_stairs',(('stair-west','stair-east'),)),Scenario('both_exits',(('exit-west','exit-east'),)),
      Scenario('congestion',special='congestion'),Scenario('missing_evidence',special='missing'),Scenario('stale_evidence',special='stale'),
      Scenario('ground_step_free',profile='step_free'),Scenario('upper_step_free',profile='step_free'),
      Scenario('active_shaking',special='shaking'),Scenario('post_shaking',special='post_shaking'),
      Scenario('recovery',((),('stair-west','stair-east'),()))]
