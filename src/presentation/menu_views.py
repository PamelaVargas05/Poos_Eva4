def show_role_based_menu(current_user):
    print("\n==========================================")
    print(f" SESIÓN ACTIVA: {current_user.full_name} [{current_user.role.upper()}]")
    print("==========================================")
    if current_user.is_admin():
        print("1. Gestionar Destinos (Crear/Modificar/Retirar)")
        print("2. Preparar Paquetes Turísticos e Itinerarios")
        print("3. Registrar/Actualizar Etapa del Viaje")
        print("4. Ver Todas las Reservas")
    else:
        print("1. Consultar Catálogo de Destinos y Paquetes")
        print("2. Realizar Reserva de Paquete")
        print("3. Ver Mi Historial de Reservas")
    print("0. Cerrar Sesión")