from flask import Blueprint, request, jsonify
from app.models import Member
from app import db

members = Blueprint('members', __name__)


@members.route('/')
def get_all():
    search = request.args.get('search', '')
    query = Member.query
    if search:
        query = query.filter(Member.name.contains(search))
    members_list = query.all()
    return jsonify([m.to_dict() for m in members_list])


@members.route('/<int:member_id>')
def get_one(member_id):
    member = Member.query.get_or_404(member_id)
    return jsonify(member.to_dict())


@members.route('/', methods=['POST'])
def create():
    data = request.get_json()
    if not data or 'name' not in data:
        return jsonify({'error': 'Name is required'}), 400
    
    member = Member(
        name=data['name'],
        contact=data.get('contact'),
        room_info=data.get('room_info')
    )
    db.session.add(member)
    db.session.commit()
    return jsonify(member.to_dict()), 201


@members.route('/<int:member_id>', methods=['PUT'])
def update(member_id):
    member = Member.query.get_or_404(member_id)
    data = request.get_json()
    
    if 'name' in data:
        member.name = data['name']
    if 'contact' in data:
        member.contact = data['contact']
    if 'room_info' in data:
        member.room_info = data['room_info']
    
    db.session.commit()
    return jsonify(member.to_dict())


@members.route('/<int:member_id>', methods=['DELETE'])
def delete(member_id):
    member = Member.query.get_or_404(member_id)
    db.session.delete(member)
    db.session.commit()
    return jsonify({'message': 'Member deleted'}), 200
