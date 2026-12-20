from django.shortcuts import render, get_object_or_404, redirect
from .models import Post, Category
from django.views.generic import ListView, DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from .forms import PostForm, CommentForm, RegistrationForm, ProfileForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login

# Create your views here.
def home(request):
    posts = Post.published.all()[:5]
    return render(request, 'blog/home.html', {'posts': posts})
class PostDetailView(DetailView):
    """Детальная страница поста"""
    model = Post
    template_name = 'blog/post_detail.html'
    context_object_name = 'post'

    def get_queryset(self):
        # Показываем только опубликованные посты
        return Post.published.all().select_related('author', 'category')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Получаем комментарии к посту
        context['comments'] = self.object.comments.all().select_related('author')
        # Увеличиваем счётчик просмотров
        context['form'] = CommentForm()
        post = self.object
        post.views_count += 1
        post.save(update_fields=['views_count'])
        return context


class PostListView(ListView):
    model = Post
    template_name = 'blog/post_list.html'
    context_object_name = "posts"
    paginate_by = 5

    def get_queryset(self):
        return Post.published.all().select_related('author', 'category')

class CategoryPostListView(ListView):
    """Список постов в указанной категории"""
    template_name = 'blog/post_list.html'
    context_object_name = 'posts'
    paginate_by = 5
    def get_queryset(self):
        # Получаем идентификатор категории из URL
        category_id = self.kwargs['category_id']
        # Фильтруем посты по категории и статусу опубликовано
        return Post.published.filter(category_id=category_id).select_related('author', 'category')
    def get_context_data(self, **kwargs):
        # Добавляем в контекст название категории для отображения в шаблоне
        context = super().get_context_data(**kwargs)
        category_id = self.kwargs['category_id']
        category = Category.objects.get(id=category_id)
        context['category'] = category
        return context

class PostCreateView(LoginRequiredMixin, CreateView):
    """Создание нового поста"""
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'
    success_url = reverse_lazy('post_list')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование поста"""
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'
    success_url = reverse_lazy('post_list')

    def test_func(self):
        # Проверяем, что текущий пользователь - автор поста или суперпользователь
        post = self.get_object()
        return self.request.user == post.author or self.request.user.is_superuser
    
class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Удаление поста"""
    model = Post
    template_name = 'blog/post_confirm_delete.html'
    success_url = reverse_lazy('post_list')

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author or self.request.user.is_superuser

def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Автоматический вход после регистрации
            login(request, user)
            return redirect('home')
    else:
        form = RegistrationForm()
    return render(request, 'blog/register.html', {'form': form})

def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id, status=Post.PUBLISHED)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            return redirect('post_detail', pk=post.id)
    else:
        form = CommentForm()
    return render(request, 'blog/add_comment.html', {'form': form, 'post': post})

def profile(request):
    # Показываем профиль текущего пользователя
    return render(request, 'blog/profile.html', {'profile': request.user.profile})

def profile_edit(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user.profile)
        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user.profile)
    return render(request, 'blog/profile_edit.html', {'form': form})