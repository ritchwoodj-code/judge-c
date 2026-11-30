# Scene 05: From the finding to the environment

I turned that single finding into a template that the generator can repeat many times.
Template T01 tests whether the reconciliation failure holds across many generated tasks.

In T01 the agent reviews an access-panel proposal for mechanical terminal units.
The agent checks that proposal against the equipment schedule, the room finish schedule and the reflected ceiling plans.
The agent then reports the corrected count, the corrected price and every conflict it found.

The generator builds each T01 task from its own seed, so each task gets its own answers.
Each seed draws new rooms, new ceiling types and new terminal unit locations.
A model can't memorize one answer key, because every seed gives it a new one.

My grader scores the count, the price and each conflict as separate checks.
That way one missed conflict costs the agent exactly one check and nothing more.
Nine more templates carry the same idea into fire alarm, doors, elevators, pumps and closeout.
