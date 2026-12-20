# Scoped dependency replay

A declared edge is directed from supporting evidence or claim version to a dependent claim version. `requires`, `supports` and `independent_support` are separate labels. Cycle-safe traversal terminates because each node is expanded at most once. Reached claims need reverification; this report does not rewrite historical verification, pronounce any claim false, or automatically uphold a claim because an independent support remains. An unaffected source with an explicitly declared independent-support edge is returned separately for review.

This is a bounded deterministic replay over caller-supplied versioned relationships. After version changes, build a new graph; there is no silent rebinding to a claim's newest version and no background invalidation or dispatch. Reviewers still must verify that source objects and support labels are warranted.
