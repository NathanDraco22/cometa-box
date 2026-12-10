// Command demo runs a CRUD cycle against a real MongoDB.
//
// It is the manual smoke test of the Go package: create a client, create an
// appointment, read the calendar range, patch it and soft delete both.
//
//	MONGO_URL=mongodb://localhost:27017 SERVIN=demo go run ./cmd/demo
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"os/signal"
	"syscall"
	"time"

	"appointment_business/core/tenant"
	"appointment_business/models"
	"appointment_business/opt"
	"appointment_business/repos/v1/appointments"
	appointmentsdata "appointment_business/repos/v1/appointments/data"
	"appointment_business/repos/v1/clients"
	clientsdata "appointment_business/repos/v1/clients/data"
	"appointment_business/services/mongo"
)

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	nickname := os.Getenv("SERVIN")
	if nickname == "" {
		nickname = "demo_tenant"
	}
	ctx = tenant.With(ctx, tenant.Context{Nickname: nickname})

	fmt.Printf("tenant: %s\n", nickname)

	if err := mongo.Get().EnsureIndexes(ctx, nickname); err != nil {
		fail("ensure indexes", err)
	}
	defer func() {
		if err := mongo.Get().Close(context.Background()); err != nil {
			fmt.Printf("close mongo: %v\n", err)
		}
	}()

	clientsRepo := clients.New(clientsdata.NewClientsDataSource())
	appointmentsRepo := appointments.New(appointmentsdata.NewAppointmentsDataSource())

	client, err := clientsRepo.Create(ctx, models.CreateClient{
		FullName: "Ana López",
		Phone:    "5551",
	})
	if err != nil {
		fail("create client", err)
	}
	printJSON("created client", client)

	start := time.Now().UTC().Add(24 * time.Hour).Truncate(time.Hour)
	appointment, err := appointmentsRepo.Create(ctx, models.CreateAppointment{
		Reason:           "Revisión dental",
		ClientID:         client.ID,
		ClientName:       client.FullName,
		ClientPhone:      client.Phone,
		AssignedUserID:   "user-1",
		AssignedUserName: "Dra. Ruiz",
		CreatedByUserID:  "user-admin",
		StartAt:          start.UnixMilli(),
		EndAt:            start.Add(time.Hour).UnixMilli(),
	})
	if err != nil {
		fail("create appointment", err)
	}
	printJSON("created appointment", appointment)

	occurrences, err := appointmentsRepo.InRange(ctx, appointments.RangeParams{
		StartMs:          start.Add(-time.Hour).UnixMilli(),
		EndMs:            start.Add(2 * time.Hour).UnixMilli(),
		ExpandRecurrence: true,
	})
	if err != nil {
		fail("list range", err)
	}
	fmt.Printf("appointments in range: %d\n", len(occurrences))

	notes := "Confirmar por teléfono"
	updated, err := appointmentsRepo.Update(ctx, appointment.ID, models.UpdateAppointment{
		Notes: opt.Some(&notes),
	})
	if err != nil {
		fail("update appointment", err)
	}
	printJSON("updated appointment", updated)

	if _, err := appointmentsRepo.Delete(ctx, appointment.ID); err != nil {
		fail("delete appointment", err)
	}
	if _, err := clientsRepo.Delete(ctx, client.ID); err != nil {
		fail("delete client", err)
	}
	fmt.Println("soft-deleted appointment and client")
}

func printJSON(label string, value any) {
	encoded, err := json.MarshalIndent(value, "", "  ")
	if err != nil {
		fail("encode "+label, err)
	}
	fmt.Printf("%s:\n%s\n", label, encoded)
}

func fail(action string, err error) {
	fmt.Fprintf(os.Stderr, "%s: %v\n", action, err)
	os.Exit(1)
}
