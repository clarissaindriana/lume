from django.shortcuts import render, redirect, get_object_or_404
from message.forms import MessageForm
from message.models import Chat, Message
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

@login_required(login_url='authentication:login')
def create_chat(request):
    if(request.user.profile.role == "user"):
        user_valid = User.objects.filter(profile__role='seller')
    else:
        existing_chats = Chat.objects.all()
        users_selected = set()

        for chat in existing_chats:
            chat_users_set = set(chat.users.all())
            if request.user in chat_users_set:
                chat_users_set.remove(request.user)
                users_selected.update(user.id for user in chat_users_set)
        user_valid = User.objects.filter(id__in=users_selected)
    return render(request, 'create_chat.html', {'users': user_valid, 'user_loggedin':request.user, 'existing_messages':Message.objects.all().order_by('-timestamp')})

@login_required(login_url='authentication:login')
def handle_room(request, selected_user_id):
    selected_user = get_object_or_404(User, id=selected_user_id)
    all_users = [selected_user, request.user]

    existing_chats = Chat.objects.filter(users__in=all_users).distinct()
    for chat in existing_chats:
        chat_users_set = set(chat.users.all())
        if chat_users_set == set(all_users):
            return redirect('message:send_message', chat_id=chat.id)

    chat = Chat.objects.create()
    chat.users.set(all_users) 
    chat.save()

    return redirect('message:send_message', chat_id=chat.id)

@login_required(login_url='authentication:login')
def send_message(request, chat_id):
    chat = get_object_or_404(Chat, pk=chat_id)

    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.chat = chat 
            message.sender = request.user
            message.save()
            
            return JsonResponse({
                'status': 'success',
                'message': {
                    'id': message.id,
                    'content': message.content,
                    'sender': message.sender.username,
                    'timestamp': message.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                }
            })
        else:
            return JsonResponse({'status': 'error', 'errors': form.errors}, status=400)
    else:
        form = MessageForm()

    return render(request, 'chat_detail.html', {'form': form, 'chat': chat})

@login_required(login_url='authentication:login')
def delete_message(request, message_id):
    message = get_object_or_404(Message, pk=message_id)
    
    # Check if the current user is the message sender or an admin
    if request.user == message.sender or request.user.is_staff:
        message.delete()
        return redirect('message:send_message', chat_id=message.chat.id)
    else:
        # Return a forbidden response for unauthorized users
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("You don't have permission to delete this message")
