from django.db import models
from django.db.models.signals import post_save, post_delete
from django.db.models import Sum

from student.models import Student
class Course(models.Model):
   course_name = models.CharField(max_length=50)
   question_number = models.PositiveIntegerField()
   total_marks = models.PositiveIntegerField()
   def __str__(self):
        return self.course_name

class Question(models.Model):
    course=models.ForeignKey(Course,on_delete=models.CASCADE)
    marks=models.PositiveIntegerField()
    question=models.CharField(max_length=600)
    option1=models.CharField(max_length=200)
    option2=models.CharField(max_length=200)
    option3=models.CharField(max_length=200)
    option4=models.CharField(max_length=200)
    cat=(('Option1','Option1'),('Option2','Option2'),('Option3','Option3'),('Option4','Option4'))
    answer=models.CharField(max_length=200,choices=cat)

class Result(models.Model):
    student = models.ForeignKey(Student,on_delete=models.CASCADE)
    exam = models.ForeignKey(Course,on_delete=models.CASCADE)
    marks = models.PositiveIntegerField()
    date = models.DateTimeField(auto_now=True)


# Signal handlers to keep Course.total_marks in sync with its Questions

def _recalculate_total_marks(course):
    total = Question.objects.filter(course=course).aggregate(Sum('marks'))['marks__sum'] or 0
    # ensure course exists and update total_marks
    course.total_marks = total
    course.save(update_fields=['total_marks'])


def question_post_save(sender, instance, **kwargs):
    _recalculate_total_marks(instance.course)


def question_post_delete(sender, instance, **kwargs):
    # instance.course is still available here
    _recalculate_total_marks(instance.course)

post_save.connect(question_post_save, sender=Question)
post_delete.connect(question_post_delete, sender=Question)

