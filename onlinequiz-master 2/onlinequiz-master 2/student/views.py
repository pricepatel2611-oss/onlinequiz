from django.shortcuts import render,redirect,reverse
from . import forms,models
from django.db.models import Sum
from django.contrib.auth.models import Group
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required,user_passes_test
from django.conf import settings
from datetime import date, timedelta
from quiz import models as QMODEL
from teacher import models as TMODEL
import json


#for showing signup/login button for student
def studentclick_view(request):
    if request.user.is_authenticated:
        return HttpResponseRedirect('afterlogin')
    return render(request,'student/studentclick.html')

def student_signup_view(request):
    userForm=forms.StudentUserForm()
    studentForm=forms.StudentForm()
    mydict={'userForm':userForm,'studentForm':studentForm}
    if request.method=='POST':
        userForm=forms.StudentUserForm(request.POST)
        studentForm=forms.StudentForm(request.POST,request.FILES)
        if userForm.is_valid() and studentForm.is_valid():
            user=userForm.save()
            user.set_password(user.password)
            user.save()
            student=studentForm.save(commit=False)
            student.user=user
            student.save()
            my_student_group = Group.objects.get_or_create(name='STUDENT')
            my_student_group[0].user_set.add(user)
        return HttpResponseRedirect('studentlogin')
    return render(request,'student/studentsignup.html',context=mydict)

def is_student(user):
    return user.groups.filter(name='STUDENT').exists()

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def student_dashboard_view(request):
    dict={
    
    'total_course':QMODEL.Course.objects.all().count(),
    'total_question':QMODEL.Question.objects.all().count(),
    }
    return render(request,'student/student_dashboard.html',context=dict)

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def student_exam_view(request):
    courses=QMODEL.Course.objects.all()
    return render(request,'student/student_exam.html',{'courses':courses})

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def take_exam_view(request,pk):
    course=QMODEL.Course.objects.get(id=pk)
    total_questions=QMODEL.Question.objects.all().filter(course=course).count()
    questions=QMODEL.Question.objects.all().filter(course=course)
    total_marks=0
    for q in questions:
        total_marks=total_marks + q.marks
    
    return render(request,'student/take_exam.html',{'course':course,'total_questions':total_questions,'total_marks':total_marks})

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def start_exam_view(request,pk):
    course=QMODEL.Course.objects.get(id=pk)
    questions=QMODEL.Question.objects.all().filter(course=course)
    if request.method=='POST':
        pass
    response= render(request,'student/start_exam.html',{'course':course,'questions':questions})
    response.set_cookie('course_id',course.id)
    # store the question IDs (display order) so we can map POSTed answers correctly
    response.set_cookie('question_ids', json.dumps([q.id for q in questions]))
    return response


@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def calculate_marks_view(request):
    print('DEBUG: calculate_marks_view called, method=', request.method)
    if request.COOKIES.get('course_id') is not None:
        course_id = request.COOKIES.get('course_id')
        course=QMODEL.Course.objects.get(id=course_id)
        
        total_marks=0
        questions=QMODEL.Question.objects.all().filter(course=course)
        print('DEBUG: questions count=', questions.count())
        # Prefer answers sent in POST (the form in start_exam.html submits answers via POST)
        if request.method == 'POST' and request.POST:
            print('DEBUG: POST data=', dict(request.POST))
            # Try to read question order from cookie so mapping is correct
            try:
                q_ids = json.loads(request.COOKIES.get('question_ids','[]'))
            except Exception as e:
                print('DEBUG: failed to load question_ids cookie', e)
                q_ids = []

            if q_ids:
                for i, q_id in enumerate(q_ids, start=1):
                    try:
                        q = QMODEL.Question.objects.get(id=q_id)
                    except QMODEL.Question.DoesNotExist:
                        continue
                    selected_ans = request.POST.get(str(i))
                    print(f'DEBUG: q_id={q_id} selected={selected_ans} actual={q.answer} marks={q.marks}')
                    if selected_ans is None:
                        continue
                    if selected_ans == q.answer:
                        total_marks += q.marks
            else:
                # Radios are named by question number (1-based) in the template
                for i, q in enumerate(questions, start=1):
                    selected_ans = request.POST.get(str(i))
                    actual_answer = q.answer
                    print(f'DEBUG: q_index={i} selected={selected_ans} actual={actual_answer} marks={q.marks}')
                    if selected_ans == actual_answer:
                        total_marks = total_marks + q.marks
        else:
            # fallback: read answers from cookies (legacy behavior)
            print('DEBUG: using cookies fallback')
            for i in range(len(questions)):
                selected_ans = request.COOKIES.get(str(i+1))
                actual_answer = questions[i].answer
                print(f'DEBUG: cookie index={i+1} selected={selected_ans} actual={actual_answer} marks={questions[i].marks}')
                if selected_ans == actual_answer:
                    total_marks = total_marks + questions[i].marks
        print('DEBUG: total_marks calculated=', total_marks)
        student = models.Student.objects.get(user_id=request.user.id)
        result = QMODEL.Result()
        result.marks=total_marks
        result.exam=course
        result.student=student
        result.save()

        return HttpResponseRedirect('view-result')



@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def view_result_view(request):
    courses=QMODEL.Course.objects.all()
    return render(request,'student/view_result.html',{'courses':courses})
    

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def check_marks_view(request,pk):
    course=QMODEL.Course.objects.get(id=pk)
    student = models.Student.objects.get(user_id=request.user.id)
    results= QMODEL.Result.objects.all().filter(exam=course).filter(student=student)
    return render(request,'student/check_marks.html',{'results':results})

@login_required(login_url='studentlogin')
@user_passes_test(is_student)
def student_marks_view(request):
    courses=QMODEL.Course.objects.all()
    return render(request,'student/student_marks.html',{'courses':courses})
