"""Illustrative curriculum records for local tests only.

IMPORTANT: These are not verified official curriculum records. Replace them
with department-approved mock/test data before the demonstration.
"""

from models.course import Course


ROWS = [
 ('AI1010','Probability',3,50,'A',1,1,'Sun 08:00 AM','Dr. Dawit'),
 ('AI1020','Intro to Computing',3,50,'A',1,1,'Mon 10:00 AM','Dr. Omar'),
 ('AI1030','Calculus I',4,50,'A',1,1,'Tue 08:00 AM','Dr. Ali'),
 ('AI1040','Programming I',3,50,'A',1,2,'Sun 10:00 AM','Kasye'),
 ('AI1050','Linear Algebra',3,50,'A',1,2,'Mon 08:00 AM','Dr. Lieilna'),
 ('AI1060','Discrete Math',3,50,'A',1,2,'Wed 10:00 AM','Dr. Ali'),
 ('AI2010','Fundamental AI',3,30,'A',2,1,'Mon 08:00 AM','Dr. Ahmed'),
 ('AI2020','OOP',2,30,'A',2,1,'Tue 10:00 AM','Dr. Mekelya'),
 ('AI2020','OOP',2,25,'B',2,1,'Tue 01:00 PM','Kasye'),
 ('AI2030','Database',3,30,'A',2,1,'Wed 09:00 AM','As. Prof'),
 ('AI2040','Algebra',4,40,'A',2,1,'Thu 08:00 AM','Dr. Lieilna'),
 ('AI2050','Python',3,30,'A',2,2,'Mon 10:00 AM','Kasye'),
 ('AI2060','Data Science',4,30,'A',2,2,'Tue 08:00 AM','Dr. Husen'),
 ('AI2070','Statistics',3,30,'A',2,2,'Thu 10:00 AM','Dr. Dawit'),
 ('AI3010','Machine Learning',4,30,'A',3,1,'Wed 11:00 AM','Dr. Ahmed'),
 ('AI3020','Algorithms',3,30,'A',3,1,'Mon 02:00 PM','Dr. Omar'),
 ('AI3030','Operating Systems',3,30,'A',3,1,'Tue 02:00 PM','Dr. Husen'),
 ('AI3040','Deep Learning',4,30,'A',3,2,'Sun 11:00 AM','Dr. Ahmed'),
 ('AI3050','NLP',3,30,'A',3,2,'Mon 11:00 AM','Dr. Mekelya'),
 ('AI3060','Computer Vision',3,30,'A',3,2,'Thu 02:00 PM','Dr. Husen'),
 ('AI4010','Reinforcement Learning',3,25,'A',4,1,'Sun 02:00 PM','Dr. Ahmed'),
 ('AI4020','AI Ethics',2,25,'A',4,1,'Tue 11:00 AM','Dr. Dawit'),
 ('AI4030','Capstone I',3,25,'A',4,1,'Wed 02:00 PM','Dr. Omar'),
 ('AI4040','Capstone II',4,25,'A',4,2,'Mon 09:00 AM','Dr. Omar'),
 ('AI4050','Big Data',3,25,'A',4,2,'Tue 09:00 AM','Dr. Husen'),
 ('AI4060','Internship',3,25,'A',4,2,'Fri 09:00 AM','As. Prof'),
]


def build_sample_courses():
    return [Course(code, title, cr, cap, sec, year=year, semester=sem,
                   schedule=sched, instructor=instr)
            for code, title, cr, cap, sec, year, sem, sched, instr in ROWS]
