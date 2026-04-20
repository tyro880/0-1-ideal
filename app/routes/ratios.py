from flask import Blueprint, request, jsonify
from app.models import SplitRatio
from app import db

ratios = Blueprint('ratios', __name__)


@ratios.route('/')
def get_all():
    ratios_list = SplitRatio.query.all()
    return jsonify([r.to_dict() for r in ratios_list])


@ratios.route('/<int:ratio_id>')
def get_one(ratio_id):
    ratio = SplitRatio.query.get_or_404(ratio_id)
    return jsonify(ratio.to_dict())


@ratios.route('/', methods=['POST'])
def create():
    data = request.get_json()
    
    if not data or 'name' not in data or 'ratios' not in data:
        return jsonify({'error': 'Name and ratios are required'}), 400
    
    ratios_data = data['ratios']
    
    if not isinstance(ratios_data, dict):
        return jsonify({'error': 'Ratios must be a dictionary'}), 400
    
    total = 0
    for member_id, ratio in ratios_data.items():
        try:
            total += float(ratio)
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid ratio value'}), 400
    
    if abs(total - 100) > 0.01:
        return jsonify({'error': f'Ratio sum must be 100%, current sum: {total}'}), 400
    
    ratio = SplitRatio(
        name=data['name'],
        description=data.get('description'),
        ratios=ratios_data
    )
    db.session.add(ratio)
    db.session.commit()
    return jsonify(ratio.to_dict()), 201


@ratios.route('/<int:ratio_id>', methods=['PUT'])
def update(ratio_id):
    ratio = SplitRatio.query.get_or_404(ratio_id)
    data = request.get_json()
    
    if 'name' in data:
        ratio.name = data['name']
    if 'description' in data:
        ratio.description = data['description']
    if 'ratios' in data:
        ratios_data = data['ratios']
        
        if not isinstance(ratios_data, dict):
            return jsonify({'error': 'Ratios must be a dictionary'}), 400
        
        total = 0
        for member_id, r in ratios_data.items():
            try:
                total += float(r)
            except (ValueError, TypeError):
                return jsonify({'error': 'Invalid ratio value'}), 400
        
        if abs(total - 100) > 0.01:
            return jsonify({'error': f'Ratio sum must be 100%, current sum: {total}'}), 400
        
        ratio.ratios = ratios_data
    
    db.session.commit()
    return jsonify(ratio.to_dict())


@ratios.route('/<int:ratio_id>', methods=['DELETE'])
def delete(ratio_id):
    ratio = SplitRatio.query.get_or_404(ratio_id)
    db.session.delete(ratio)
    db.session.commit()
    return jsonify({'message': 'Ratio deleted'}), 200
