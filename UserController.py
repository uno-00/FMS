from UserModel import UserModel
from RoleModels import RoleModel
from PermissionModel import PermissionModel
from database.database_connection import get_connection


class UserController:
    def __init__(self):
        self.user_model = UserModel()
        self.role_model = RoleModel()
        self.permission_model = PermissionModel()

    def get_all_users(self):
        return self.user_model.get_all_users()

    def get_user_by_id(self, user_id):
        return self.user_model.get_user_by_id(user_id)

    def update_user_permissions(self, user_id, values):
        return self.user_model.update_user_permissions(user_id, values)

    def load_users_table(self):
        return self.user_model.load_users_table()

    def get_user_edit_data(self, user_id):
        return self.user_model.get_user_by_id(user_id)
    
    
    def insert_user(self, name, user_id, password, role_name, office, bits):
        return self.user_model.insert_user(
            name, user_id, password, role_name, office, bits
        )
            
    def update_user_with_role(self, user_id, role_name, values):
        return self.user_model.update_user_with_role(user_id, role_name, values)