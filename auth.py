from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from flask_login import login_user, logout_user, login_required, current_user
from models import User, db
import re

auth_bp = Blueprint('auth', __name__)

def validate_email(email):
    """Valida formato do email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password):
    """Valida se a senha atende aos requisitos mínimos"""
    if len(password) < 6:
        return False, "A senha deve ter pelo menos 6 caracteres"
    return True, "Senha válida"

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Página de login"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username_or_email = request.form.get('username_or_email', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)
        
        if not username_or_email or not password:
            flash('Por favor, preencha todos os campos', 'error')
            return render_template('auth/login.html')
        
        # Buscar usuário por username ou email
        user = User.query.filter(
            (User.username == username_or_email) | 
            (User.email == username_or_email)
        ).first()
        
        if user and user.check_password(password):
            if user.is_active:
                login_user(user, remember=bool(remember))
                next_page = request.args.get('next')
                if next_page:
                    return redirect(next_page)
                return redirect(url_for('dashboard'))
            else:
                flash('Sua conta foi desativada. Entre em contato com o administrador.', 'error')
        else:
            flash('Usuário ou senha incorretos', 'error')
    
    return render_template('auth/login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Página de cadastro"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validações
        errors = []
        
        if not username or len(username) < 3:
            errors.append('O nome de usuário deve ter pelo menos 3 caracteres')
        
        if not email or not validate_email(email):
            errors.append('Por favor, digite um email válido')
        
        password_valid, password_msg = validate_password(password)
        if not password_valid:
            errors.append(password_msg)
        
        if password != confirm_password:
            errors.append('As senhas não coincidem')
        
        # Verificar se usuário já existe
        if User.query.filter_by(username=username).first():
            errors.append('Este nome de usuário já está em uso')
        
        if User.query.filter_by(email=email).first():
            errors.append('Este email já está cadastrado')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('auth/register.html')
        
        # Criar novo usuário
        try:
            user = User(username=username, email=email)
            user.set_password(password)
            
            db.session.add(user)
            db.session.commit()
            
            flash('Cadastro realizado com sucesso! Você pode fazer login agora.', 'success')
            return redirect(url_for('auth.login'))
        
        except Exception as e:
            db.session.rollback()
            flash('Erro ao criar conta. Tente novamente.', 'error')
            print(f"Erro ao criar usuário: {e}")
    
    return render_template('auth/register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    """Logout do usuário"""
    logout_user()
    flash('Você saiu da sua conta', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile')
@login_required
def profile():
    """Página de perfil do usuário"""
    return render_template('auth/profile.html', user=current_user)

@auth_bp.route('/update-profile', methods=['POST'])
@login_required
def update_profile():
    """Atualizar perfil do usuário"""
    email = request.form.get('email', '').strip().lower()
    current_password = request.form.get('current_password', '')
    new_password = request.form.get('new_password', '')
    confirm_password = request.form.get('confirm_password', '')
    
    errors = []
    
    # Validar email
    if email != current_user.email:
        if not validate_email(email):
            errors.append('Por favor, digite um email válido')
        elif User.query.filter(User.email == email, User.id != current_user.id).first():
            errors.append('Este email já está em uso')
    
    # Validar mudança de senha
    if new_password:
        if not current_password:
            errors.append('Digite sua senha atual para alterar a senha')
        elif not current_user.check_password(current_password):
            errors.append('Senha atual incorreta')
        else:
            password_valid, password_msg = validate_password(new_password)
            if not password_valid:
                errors.append(password_msg)
            elif new_password != confirm_password:
                errors.append('As novas senhas não coincidem')
    
    if errors:
        for error in errors:
            flash(error, 'error')
        return redirect(url_for('auth.profile'))
    
    try:
        # Atualizar dados
        current_user.email = email
        if new_password:
            current_user.set_password(new_password)
        
        db.session.commit()
        flash('Perfil atualizado com sucesso!', 'success')
    
    except Exception as e:
        db.session.rollback()
        flash('Erro ao atualizar perfil', 'error')
        print(f"Erro ao atualizar perfil: {e}")
    
    return redirect(url_for('auth.profile'))