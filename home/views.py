from django.shortcuts import redirect, render

def index(request):
    if not request.user.is_authenticated:
        return redirect('accounts.login')

    account = getattr(request.user, 'account', None)
    role = getattr(account, 'role', None)

    if request.user.is_superuser or role == 'recruiter':
        return redirect('jobs.dashboard')
    if role == 'candidate':
        return redirect('jobs.index')

    template_data = {'title': 'Launch Your Career'}
    return render(request, 'home/index.html', {'template_data': template_data})
def about(request):
    return render(request, 'home/about.html')    