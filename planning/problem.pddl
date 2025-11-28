
(define (problem tabletop_task)
  (:domain tabletop_manipulation)
  
  (:objects obj_0 obj_1 obj_2 obj_3 obj_4)
  
  (:init
    (handempty)
  )

  (:goal (and
    (clear obj_0)
    (on obj_1 obj_2)
  ))
)