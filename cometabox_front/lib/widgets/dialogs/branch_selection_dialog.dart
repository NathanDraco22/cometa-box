import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

/// Selector de sucursal activa (patrón OKF `showBranchSelectionDialog`).
Future<BranchInDb?> showBranchSelectionDialog(
  BuildContext context,
  List<BranchInDb> branches,
) {
  return showDialog<BranchInDb>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: const Text('Cambiar sucursal'),
      content: SizedBox(
        width: 380,
        child: branches.isEmpty
            ? const Text('No hay otras sucursales disponibles.')
            : ListView.separated(
                shrinkWrap: true,
                itemCount: branches.length,
                separatorBuilder: (_, _) => const SizedBox(height: 6),
                itemBuilder: (_, index) {
                  final branch = branches[index];
                  return ListTile(
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                      side: BorderSide(
                        color: Theme.of(ctx).colorScheme.outlineVariant,
                      ),
                    ),
                    leading: const Icon(Icons.store_outlined),
                    title: Text(branch.name),
                    subtitle: branch.address.isNotEmpty
                        ? Text(
                            branch.address,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          )
                        : null,
                    onTap: () => Navigator.of(ctx).pop(branch),
                  );
                },
              ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(ctx).pop(null),
          child: const Text('Cancelar'),
        ),
      ],
    ),
  );
}
