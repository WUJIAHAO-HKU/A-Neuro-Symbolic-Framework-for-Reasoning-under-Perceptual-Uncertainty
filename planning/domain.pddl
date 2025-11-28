(define (domain tabletop_manipulation)
  (:requirements :strips)
  (:predicates 
    (on ?x ?y)
    (clear ?x)
    (handempty)
    (holding ?x)
    (leftof ?x ?y)
    (closeto ?x ?y)
    (touching ?x ?y)
  )
  (:action pick
    :parameters (?x)
    :precondition (and (clear ?x) (handempty))
    :effect (and (holding ?x) (not (handempty)) (not (clear ?x))))
  (:action place
    :parameters (?x ?y)
    :precondition (and (holding ?x) (clear ?y))
    :effect (and (handempty) (not (holding ?x)) (on ?x ?y) (not (clear ?y)) (clear ?x)))
  (:action look_closer
    :parameters (?x)
    :precondition (handempty)
    :effect (handempty))
  (:action push_obstacle
    :parameters (?x)
    :precondition (handempty)
    :effect (handempty))
)