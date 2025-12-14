import os
import uuid
from flask import Blueprint, request, flash, redirect, url_for, send_from_directory, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.models import Attachment, SystemInstance
from app.routes.auth import role_required

attachments_bp = Blueprint('attachments', __name__, url_prefix='/attachments')

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'xls', 'xlsx', 'txt'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_upload_folder():
    upload_folder = os.path.join(current_app.root_path, '..', 'uploads')
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)
    return upload_folder


@attachments_bp.route('/upload/system/<int:system_id>', methods=['POST'])
@role_required(['admin', 'senior_engineer'])
def upload_to_system(system_id):
    system = SystemInstance.query.get_or_404(system_id)
    
    if 'file' not in request.files or request.files['file'].filename == '':
        flash('Файл не выбран', 'error')
        return redirect(url_for('systems.view_system', id=system_id))
    
    file = request.files['file']
    
    if not allowed_file(file.filename):
        flash('Недопустимый тип файла', 'error')
        return redirect(url_for('systems.view_system', id=system_id))
    
    original_filename = secure_filename(file.filename)
    ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
    unique_filename = f"{uuid.uuid4().hex}.{ext}"
    
    upload_folder = get_upload_folder()
    file_path = os.path.join(upload_folder, unique_filename)
    file.save(file_path)
    
    attachment = Attachment(
        filename=unique_filename,
        original_filename=original_filename,
        file_type=ext,
        file_size=os.path.getsize(file_path),
        system_instance_id=system_id,
        uploaded_by_user_id=current_user.id,
        description=request.form.get('description', '')
    )
    db.session.add(attachment)
    db.session.commit()
    
    flash('Файл успешно загружен', 'success')
    return redirect(url_for('systems.view_system', id=system_id))


@attachments_bp.route('/download/<int:attachment_id>')
@login_required
def download(attachment_id):
    attachment = Attachment.query.get_or_404(attachment_id)
    return send_from_directory(get_upload_folder(), attachment.filename, as_attachment=True, download_name=attachment.original_filename)


@attachments_bp.route('/delete/<int:attachment_id>', methods=['POST'])
@role_required(['admin', 'senior_engineer'])
def delete(attachment_id):
    attachment = Attachment.query.get_or_404(attachment_id)
    system_id = attachment.system_instance_id
    
    file_path = os.path.join(get_upload_folder(), attachment.filename)
    if os.path.exists(file_path):
        os.remove(file_path)
    
    db.session.delete(attachment)
    db.session.commit()
    
    flash('Файл удалён', 'success')
    return redirect(url_for('systems.view_system', id=system_id))
